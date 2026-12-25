"""The one place where portfolio values are calculated."""
from apps.trading.charges import ZERO, money
from apps.trading.models import Trade
from apps.wallet.models import Wallet
from services import market_data


def percent(part, whole):
    return money(part * 100 / whole) if whole else ZERO


def holdings(user):
    prices, sectors = market_data.price_map(), market_data.sector_of()
    rows = []
    for h in user.holdings.all():
        average = money(h.total_cost / h.quantity)
        live = h.symbol in prices
        price = prices.get(h.symbol, average)  # no price at all: show cost, and say so
        value = money(price * h.quantity)
        rows.append({
            "symbol": h.symbol, "sector": sectors.get(h.symbol, "Other"),
            "quantity": h.quantity, "reserved_quantity": h.reserved_quantity,
            "available_quantity": h.available_quantity, "average_price": average,
            "investment": h.total_cost, "current_price": price, "price_available": live,
            "market_value": value, "unrealized_pnl": value - h.total_cost,
            "unrealized_pnl_percent": percent(value - h.total_cost, h.total_cost),
        })
    return rows


def trades(user):
    """Trades since the last wallet reset."""
    wallet = Wallet.objects.get(user=user)
    result = Trade.objects.filter(order__user=user).select_related("order")
    return result.filter(executed_at__gt=wallet.reset_at) if wallet.reset_at else result


def overview(user):
    rows = holdings(user)
    wallet = Wallet.objects.get(user=user)
    investment = sum((r["investment"] for r in rows), ZERO)
    value = sum((r["market_value"] for r in rows), ZERO)
    realized = sum((t.realized_pnl for t in trades(user)), ZERO)
    return {
        "cash_balance": wallet.balance, "reserved_balance": wallet.reserved,
        "available_balance": wallet.available, "investment": investment, "market_value": value,
        "net_worth": wallet.balance + value, "unrealized_pnl": value - investment,
        "realized_pnl": realized, "total_pnl": value - investment + realized,
        "return_percent": percent(value - investment + realized,
                                  investment + sum((t.net_amount - t.realized_pnl for t in trades(user)
                                                    if t.order.side == "SELL"), ZERO)),
        "holdings_count": len(rows),
    }
