from apps.portfolio import services as portfolio
from apps.trading.charges import ZERO, money
from apps.trading.models import Order


def allocation(user):
    rows = portfolio.holdings(user)
    total = sum((r["market_value"] for r in rows), ZERO)
    sectors = {}
    for r in rows:
        sectors[r["sector"]] = sectors.get(r["sector"], ZERO) + r["market_value"]
    return {
        "by_stock": [{"symbol": r["symbol"], "value": r["market_value"],
                      "percent": portfolio.percent(r["market_value"], total)} for r in rows],
        "by_sector": [{"sector": s, "value": v, "percent": portfolio.percent(v, total)}
                      for s, v in sorted(sectors.items(), key=lambda x: -x[1])],
    }


def risk(user):
    """Simple concentration check: how much depends on a few stocks."""
    stocks = allocation(user)["by_stock"]
    if not stocks:
        return {"level": "NONE", "largest_holding_percent": ZERO, "diversification_score": ZERO,
                "note": "You have no holdings."}
    largest = max(s["percent"] for s in stocks)
    concentration = sum((s["percent"] / 100) ** 2 for s in stocks)
    level = "HIGH" if largest > 50 else "MEDIUM" if largest > 25 else "LOW"
    return {"level": level, "largest_holding_percent": largest,
            "diversification_score": money((1 - concentration) * 100),
            "note": "Basic educational indicator based only on concentration."}


def per_stock(user):
    result = {}
    empty = lambda s: {"symbol": s, "trades": 0, "bought": 0, "sold": 0, "charges": ZERO,
                       "realized_pnl": ZERO, "unrealized_pnl": ZERO}
    for t in portfolio.trades(user):
        row = result.setdefault(t.order.symbol, empty(t.order.symbol))
        row["trades"] += 1
        row["bought" if t.order.side == "BUY" else "sold"] += t.quantity
        row["charges"] += t.total_charges
        row["realized_pnl"] += t.realized_pnl
    for h in portfolio.holdings(user):
        result.setdefault(h["symbol"], empty(h["symbol"]))["unrealized_pnl"] = h["unrealized_pnl"]
    return sorted(result.values(), key=lambda r: r["symbol"])


def behaviour(user):
    orders = Order.objects.filter(user=user)
    trades = list(portfolio.trades(user))
    sells = [t for t in trades if t.order.side == "SELL"]
    wins = sum(1 for t in sells if t.realized_pnl > 0)
    total = orders.count()
    return {
        "total_orders": total,
        "by_status": {s: orders.filter(status=s).count() for s in Order.Status.values},
        "by_side": {s: orders.filter(side=s).count() for s in Order.Side.values},
        "by_type": {s: orders.filter(order_type=s).count() for s in Order.Type.values},
        "cancel_rate_percent": portfolio.percent(money(orders.filter(status="CANCELLED").count() + ZERO), total),
        "win_rate_percent": portfolio.percent(wins + ZERO, len(sells)),
        "total_charges_paid": sum((t.total_charges for t in trades), ZERO),
        "most_traded": sorted(per_stock(user), key=lambda r: -r["trades"])[:5],
    }
