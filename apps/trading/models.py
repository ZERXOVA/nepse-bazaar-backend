from django.conf import settings
from django.db import models
from django.db.models import Q


class Order(models.Model):
    class Side(models.TextChoices):
        BUY = "BUY"
        SELL = "SELL"

    class Type(models.TextChoices):
        MARKET = "MARKET"
        LIMIT = "LIMIT"

    class Status(models.TextChoices):
        PENDING = "PENDING"
        EXECUTED = "EXECUTED"
        CANCELLED = "CANCELLED"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")
    symbol = models.CharField(max_length=20)
    side = models.CharField(max_length=4, choices=Side.choices)
    order_type = models.CharField(max_length=6, choices=Type.choices)
    quantity = models.PositiveIntegerField()
    limit_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    with_charges = models.BooleanField(default=True)
    reserved_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)  # buy orders only
    note = models.CharField(max_length=200, blank=True)  # why it is still pending
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "status"]), models.Index(fields=["status", "symbol"])]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="order_quantity_positive"),
            models.CheckConstraint(condition=Q(limit_price__isnull=True) | Q(limit_price__gt=0),
                                   name="order_limit_price_positive"),
        ]

    def __str__(self):
        return f"#{self.pk} {self.side} {self.quantity} {self.symbol}"


class Trade(models.Model):
    """An executed order. The one-to-one link makes double execution impossible."""
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="trade")
    price = models.DecimalField(max_digits=14, decimal_places=2)
    quantity = models.PositiveIntegerField()
    gross = models.DecimalField(max_digits=18, decimal_places=2)
    commission = models.DecimalField(max_digits=14, decimal_places=2)
    sebon_fee = models.DecimalField(max_digits=14, decimal_places=2)
    dp_fee = models.DecimalField(max_digits=14, decimal_places=2)
    capital_gains_tax = models.DecimalField(max_digits=14, decimal_places=2)
    total_charges = models.DecimalField(max_digits=14, decimal_places=2)
    net_amount = models.DecimalField(max_digits=18, decimal_places=2)  # paid (buy) or received (sell)
    realized_pnl = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    price_time = models.CharField(max_length=40, blank=True)
    stale_price = models.BooleanField(default=False)
    executed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-executed_at", "-id"]


class OrderHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="history")
    action = models.CharField(max_length=10)  # CREATED, EDITED, CANCELLED, EXECUTED
    details = models.CharField(max_length=250)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "Order history"
