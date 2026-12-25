from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Wallet(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wallet")
    balance = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    reserved = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    simulate_charges = models.BooleanField(default=True)
    reset_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(balance__gte=0), name="wallet_balance_not_negative"),
            models.CheckConstraint(condition=Q(reserved__gte=0) & Q(reserved__lte=F("balance")),
                                   name="wallet_reserved_within_balance"),
        ]

    @property
    def available(self):
        return self.balance - self.reserved

    def __str__(self):
        return f"{self.user} wallet"


class WalletTransaction(models.Model):
    class Type(models.TextChoices):
        INITIAL = "INITIAL"
        DEPOSIT = "DEPOSIT"
        WITHDRAW = "WITHDRAW"
        BUY = "BUY"
        SELL = "SELL"
        RESET = "RESET"

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name="transactions")
    type = models.CharField(max_length=10, choices=Type.choices)
    amount = models.DecimalField(max_digits=18, decimal_places=2)  # + money in, - money out
    balance_after = models.DecimalField(max_digits=18, decimal_places=2)
    description = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["wallet", "-created_at"])]
