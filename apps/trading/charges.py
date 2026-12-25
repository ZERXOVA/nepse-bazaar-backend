"""All fee calculations. Rates live in settings.TRADING_CHARGES."""
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings

ZERO = Decimal("0.00")


def money(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate(side, gross, cost_basis=ZERO, enabled=True):
    rates = settings.TRADING_CHARGES
    fees = {"commission": ZERO, "sebon_fee": ZERO, "dp_fee": ZERO, "capital_gains_tax": ZERO}
    if enabled:
        fees["commission"] = money(gross * rates["commission_percent"] / 100)
        fees["sebon_fee"] = money(gross * rates["sebon_fee_percent"] / 100)
        fees["dp_fee"] = money(rates["dp_fee"])
        if side == "SELL":
            profit = gross - sum(fees.values()) - cost_basis
            fees["capital_gains_tax"] = money(max(profit, ZERO) * rates["capital_gains_tax_percent"] / 100)
    fees["total_charges"] = sum(fees.values(), ZERO)
    return fees
