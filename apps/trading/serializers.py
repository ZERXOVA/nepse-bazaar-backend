from decimal import Decimal

from rest_framework import serializers

from .engine import MAX_QUANTITY
from .models import Order, OrderHistory, Trade


class TradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Trade
        exclude = ["id", "order"]


class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderHistory
        fields = ["action", "details", "created_at"]


class OrderSerializer(serializers.ModelSerializer):
    trade = serializers.SerializerMethodField()

    class Meta:
        model = Order
        exclude = ["user"]

    def get_trade(self, order):
        trade = getattr(order, "trade", None)
        return TradeSerializer(trade).data if trade else None


class OrderDetailSerializer(OrderSerializer):
    history = HistorySerializer(many=True, read_only=True)


def price_field():
    return serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"),
                                    required=False, allow_null=True)


class PlaceOrderSerializer(serializers.Serializer):
    symbol = serializers.CharField(max_length=20)
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY)
    order_type = serializers.ChoiceField(choices=Order.Type.choices, default="MARKET")
    limit_price = price_field()

    def validate(self, data):
        if data["order_type"] == "LIMIT" and not data.get("limit_price"):
            raise serializers.ValidationError({"limit_price": "Required for limit orders."})
        return data


class PreviewSerializer(PlaceOrderSerializer):
    side = serializers.ChoiceField(choices=Order.Side.choices)


class EditOrderSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY, required=False)
    limit_price = price_field()

    def validate(self, data):
        if not data.get("quantity") and not data.get("limit_price"):
            raise serializers.ValidationError("Send a new quantity or limit_price.")
        return data
