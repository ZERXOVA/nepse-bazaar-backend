from apps.analytics import services as analytics
from apps.portfolio import services as portfolio
from apps.trading.charges import ZERO
from apps.wallet.models import WalletTransaction
from django.utils import timezone


def in_range(moment, start, end):
    day = timezone.localtime(moment).date()
    return (not start or day >= start) and (not end or day <= end)


def trading_rows(user, symbol=None, start=None, end=None):
    return [{
        "date": timezone.localtime(t.executed_at).strftime("%Y-%m-%d %H:%M"),
        "symbol": t.order.symbol, "side": t.order.side, "quantity": t.quantity, "price": t.price,
        "charges": t.total_charges, "net_amount": t.net_amount, "realized_pnl": t.realized_pnl,
    } for t in portfolio.trades(user)
        if (not symbol or t.order.symbol == symbol) and in_range(t.executed_at, start, end)]


def portfolio_rows(user):
    keys = ["symbol", "quantity", "average_price", "current_price", "investment", "market_value", "unrealized_pnl"]
    return [{k: r[k] for k in keys} for r in portfolio.holdings(user)]


def wallet_rows(user, start=None, end=None):
    return [{"date": timezone.localtime(t.created_at).strftime("%Y-%m-%d %H:%M"), "type": t.type,
             "amount": t.amount, "balance_after": t.balance_after, "description": t.description}
            for t in WalletTransaction.objects.filter(wallet__user=user) if in_range(t.created_at, start, end)]


def pnl_rows(user, start=None, end=None):
    if start or end:
        # Unrealized profit is only known for today, so a period shows what was realized in it.
        rows = {}
        for t in portfolio.trades(user):
            if in_range(t.executed_at, start, end):
                row = rows.setdefault(t.order.symbol, {"symbol": t.order.symbol, "trades": 0,
                                                       "realized_pnl": ZERO, "charges": ZERO})
                row["trades"] += 1
                row["realized_pnl"] += t.realized_pnl
                row["charges"] += t.total_charges
        return [rows[symbol] for symbol in sorted(rows)]
    return [{"symbol": r["symbol"], "realized_pnl": r["realized_pnl"], "unrealized_pnl": r["unrealized_pnl"],
             "total_pnl": r["realized_pnl"] + r["unrealized_pnl"], "charges": r["charges"]}
            for r in analytics.per_stock(user)]


def monthly_rows(user):
    months = {}
    for t in portfolio.trades(user):
        key = timezone.localtime(t.executed_at).strftime("%Y-%m")
        row = months.setdefault(key, {"month": key, "trades": 0, "bought": ZERO, "sold": ZERO,
                                      "charges": ZERO, "realized_pnl": ZERO})
        row["trades"] += 1
        row["bought" if t.order.side == "BUY" else "sold"] += t.net_amount
        row["charges"] += t.total_charges
        row["realized_pnl"] += t.realized_pnl
    return sorted(months.values(), key=lambda r: r["month"], reverse=True)


REPORTS = {"portfolio": portfolio_rows, "trading": trading_rows, "wallet": wallet_rows,
           "pnl": pnl_rows, "monthly": monthly_rows}
DATED = {"trading", "wallet", "pnl"}  # reports that accept ?from=YYYY-MM-DD&to=YYYY-MM-DD
