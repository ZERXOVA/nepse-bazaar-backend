"""Trading rules. Every change locks the user's wallet first (see wallet.services).
Prices come only from services.market_data."""
from django.db import transaction
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.portfolio.models import Holding
from apps.wallet.models import WalletTransaction
from apps.wallet.services import locked_wallet, record
from services import market_data

from .charges import ZERO, calculate, money
from .models import Order, OrderHistory, Trade

MAX_QUANTITY = 1_000_000


def log(order, action, details):
    OrderHistory.objects.create(order=order, action=action, details=details[:250])


def describe(order):
    price = order.limit_price or "market price"
    return f"{order.order_type} {order.side} {order.quantity} {order.symbol} at {price}"


def reserve(order, wallet, price):
    """Set aside cash (buy) or shares (sell) for a pending order."""
    if order.side == Order.Side.BUY:
        gross = money(price * order.quantity)
        needed = gross + calculate("BUY", gross, enabled=order.with_charges)["total_charges"]
        if needed > wallet.available:
            raise ValidationError({"detail": f"Not enough available balance. Needed {needed}, available {wallet.available}."})
        order.reserved_amount = needed
        wallet.reserved += needed
        wallet.save()
    else:
        holding = Holding.objects.filter(user=order.user, symbol=order.symbol).first()
        free = holding.available_quantity if holding else 0
        if order.quantity > free:
            raise ValidationError({"detail": f"Not enough shares. You can sell {free} {order.symbol}."})
        holding.reserved_quantity += order.quantity
        holding.save()


def release(order, wallet):
    if order.side == Order.Side.BUY:
        wallet.reserved -= order.reserved_amount
        order.reserved_amount = ZERO
        wallet.save()
    else:
        holding = Holding.objects.get(user=order.user, symbol=order.symbol)
        holding.reserved_quantity -= order.quantity
        holding.save()


def preview(user, symbol, side, order_type, quantity, limit_price=None):
    """Estimate an order without creating it. Uses the same charge rules as execution."""
    quote = market_data.quote(symbol)
    wallet = user.wallet
    price = limit_price if order_type == "LIMIT" else money(quote["price"])
    gross = money(price * quantity)
    holding = Holding.objects.filter(user=user, symbol=quote["symbol"]).first()
    cost = money(holding.total_cost * min(quantity, holding.quantity) / holding.quantity) if holding else ZERO
    fees = calculate(side, gross, cost, enabled=wallet.simulate_charges)
    total = gross + fees["total_charges"] if side == "BUY" else gross - fees["total_charges"]
    return {"symbol": quote["symbol"], "price": str(price), "gross": str(gross),
            **{k: str(v) for k, v in fees.items()}, "total": str(total),
            "with_charges": wallet.simulate_charges,
            "available_quantity": holding.available_quantity if holding else 0,
            "market_open": market_data.is_market_open(),
            "last_updated": quote["last_updated"], "stale": quote["stale"]}


def place_order(user, symbol, side, order_type, quantity, limit_price=None):
    quote = market_data.quote(symbol)  # also checks that the symbol exists
    with transaction.atomic():
        wallet = locked_wallet(user)
        order = Order(user=user, symbol=quote["symbol"], side=side, order_type=order_type,
                      quantity=quantity, limit_price=limit_price if order_type == "LIMIT" else None,
                      with_charges=wallet.simulate_charges)
        reserve(order, wallet, order.limit_price or quote["price"])
        order.save()
        log(order, "CREATED", describe(order))
    return try_execute(order.pk)


def try_execute(order_id):
    """Execute the order if its conditions are met. Safe to call many times."""
    order = Order.objects.get(pk=order_id)
    if order.status != Order.Status.PENDING:
        return order
    try:
        quote = market_data.quote(order.symbol)
    except APIException:
        return _wait(order, "Price is not available right now.")
    if order.order_type == Order.Type.MARKET and not market_data.is_market_open():
        return _wait(order, "Queued until the market opens.")

    with transaction.atomic():
        wallet = locked_wallet(order.user)
        order = Order.objects.select_for_update().get(pk=order_id)
        if order.status != Order.Status.PENDING:
            return order
        price = money(quote["price"])
        if order.order_type == Order.Type.LIMIT:
            buy = order.side == Order.Side.BUY
            if (buy and price > order.limit_price) or (not buy and price < order.limit_price):
                return _wait(order, f"Waiting for limit price. Latest price {price}.")
        return _fill(order, wallet, price, quote)


def _wait(order, note):
    Order.objects.filter(pk=order.pk, status=Order.Status.PENDING).update(note=note)
    order.refresh_from_db()
    return order


def _fill(order, wallet, price, quote):
    gross = money(price * order.quantity)
    holding = Holding.objects.filter(user=order.user, symbol=order.symbol).first()

    if order.side == Order.Side.BUY:
        fees = calculate("BUY", gross, enabled=order.with_charges)
        net, pnl = gross + fees["total_charges"], ZERO
        if net > wallet.available + order.reserved_amount:
            return _wait(order, f"Reservation is too small. Needed {net}. Edit quantity, deposit or cancel.")
        release(order, wallet)
        holding = holding or Holding(user=order.user, symbol=order.symbol)
        holding.total_cost += net  # average price includes buying charges
        holding.quantity += order.quantity
        holding.save()
        record(wallet, WalletTransaction.Type.BUY, -net, describe(order))
    else:
        if not holding or holding.quantity < order.quantity or holding.reserved_quantity < order.quantity:
            return _wait(order, "Reserved shares are missing. Please cancel this order.")
        cost = money(holding.total_cost * order.quantity / holding.quantity)
        fees = calculate("SELL", gross, cost, enabled=order.with_charges)
        net = gross - fees["total_charges"]
        pnl = net - cost
        if wallet.available + net < 0:
            return _wait(order, "Not enough balance to pay the charges.")
        holding.quantity -= order.quantity
        holding.reserved_quantity -= order.quantity
        holding.total_cost -= cost
        if holding.quantity:
            holding.save()
        else:
            holding.delete()
        record(wallet, WalletTransaction.Type.SELL, net, describe(order))

    order.status, order.note = Order.Status.EXECUTED, ""
    order.save()
    Trade.objects.create(order=order, price=price, quantity=order.quantity, gross=gross,
                         net_amount=net, realized_pnl=pnl, price_time=str(quote["price_time"])[:40],
                         stale_price=quote["stale"], **fees)
    log(order, "EXECUTED", f"Executed at {price}, charges {fees['total_charges']}")
    return order


def _pending_for_change(user, order_id):
    """Lock wallet, then order. Must be called inside a transaction."""
    wallet = locked_wallet(user)
    order = Order.objects.select_for_update().filter(pk=order_id, user=user).first()
    if not order:
        raise NotFound("Order not found.")
    if order.status != Order.Status.PENDING:
        raise ValidationError({"detail": "Only pending orders can be changed."})
    return wallet, order


def edit_order(user, order_id, quantity=None, limit_price=None):
    order = Order.objects.filter(pk=order_id, user=user).first()
    if not order:
        raise NotFound("Order not found.")
    quote = market_data.quote(order.symbol) if order.order_type == "MARKET" else None
    with transaction.atomic():
        wallet, order = _pending_for_change(user, order_id)
        if limit_price is not None and order.order_type == Order.Type.MARKET:
            raise ValidationError({"limit_price": "Market orders have no limit price."})
        before = describe(order)
        release(order, wallet)
        order.quantity = quantity or order.quantity
        order.limit_price = limit_price or order.limit_price
        order.with_charges = wallet.simulate_charges
        order.note = ""
        # If this raises, the whole transaction rolls back and the old reservation stays.
        reserve(order, wallet, order.limit_price or quote["price"])
        order.save()
        log(order, "EDITED", f"{before} -> {describe(order)}")
    return try_execute(order.pk)


@transaction.atomic
def cancel_order(user, order_id):
    wallet, order = _pending_for_change(user, order_id)
    _cancel(order, wallet)
    return order


def _cancel(order, wallet):
    release(order, wallet)
    order.status, order.note = Order.Status.CANCELLED, ""
    order.save()
    log(order, "CANCELLED", describe(order))


def cancel_all(user, wallet):
    """Used by wallet reset (the wallet is already locked)."""
    for order in Order.objects.select_for_update().filter(user=user, status=Order.Status.PENDING):
        _cancel(order, wallet)


def process_pending(user=None):
    """Recheck pending orders, oldest first."""
    orders = Order.objects.filter(status=Order.Status.PENDING)
    if user:
        orders = orders.filter(user=user)
    for order_id in list(orders.order_by("created_at").values_list("pk", flat=True)):
        try_execute(order_id)
