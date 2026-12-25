from decimal import Decimal

from django.conf import settings
from rest_framework import serializers

from services import market_data

from .models import Wallet, WalletTransaction


class WalletSerializer(serializers.ModelSerializer):
    available = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)

    class Meta:
        model = Wallet
        fields = ["balance", "reserved", "available", "simulate_charges", "updated_at"]
        read_only_fields = ["balance", "reserved", "updated_at"]


class TransactionSerializer(serializers.ModelSerializer):
    symbol = serializers.SerializerMethodField()
    stock_name = serializers.SerializerMethodField()

    def get_symbol(self, item):
        # Trade descriptions read "MARKET BUY 10 NABIL at ...".
        words = item.description.split()
        return words[3] if item.type in ("BUY", "SELL") and len(words) > 3 else None

    def get_stock_name(self, item):
        if "names" not in self.context:  # look the prices up once per request
            try:
                self.context["names"] = {s: v["name"] for s, v in market_data.stocks()["data"].items()}
            except market_data.ServiceUnavailable:
                self.context["names"] = {}
        return self.context["names"].get(self.get_symbol(item))

    class Meta:
        model = WalletTransaction
        fields = ["id", "symbol", "stock_name", "type", "amount", "balance_after", "description", "created_at"]


class DepositSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=18, decimal_places=2, min_value=Decimal("1"),
                                      max_value=settings.MAX_DEPOSIT)
