from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Holding(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="holdings")
    symbol = models.CharField(max_length=20)
    quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)
    total_cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["symbol"]
        constraints = [
            models.UniqueConstraint(fields=["user", "symbol"], name="one_holding_per_symbol"),
            models.CheckConstraint(condition=Q(reserved_quantity__lte=F("quantity")),
                                   name="holding_reserved_within_quantity"),
        ]

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    def __str__(self):
        return f"{self.user} {self.symbol} x{self.quantity}"
