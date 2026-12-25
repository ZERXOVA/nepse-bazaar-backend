from decimal import Decimal as D

from django.contrib.auth.models import User
from django.core.cache import cache

from apps.trading.models import Order, Trade
from config.test_utils import MarketTestCase


class TradingTests(MarketTestCase):
    def test_market_buy_and_sell_with_charges(self):
        self.assertEqual(self.order().data["status"], "EXECUTED")
        # 5000 + 0.40% (20) + 0.015% (0.75) + 25
        self.assertEqual(self.wallet().balance, D("994954.25"))
        self.assertEqual(self.wallet().reserved, 0)
        self.set_price("NABIL", "600")
        trade = self.order("sell").data["trade"]
        # fees 24 + 0.90 + 25 = 49.90; profit 904.35; tax 67.83
        self.assertEqual(trade["capital_gains_tax"], "67.83")
        self.assertEqual(trade["net_amount"], "5882.27")
        self.assertEqual(trade["realized_pnl"], "836.52")
        self.assertFalse(self.user.holdings.exists())

    def test_preview_creates_nothing(self):
        data = self.client.post("/api/trading/preview/", {"symbol": "NABIL", "side": "BUY", "quantity": 10},
                                format="json").data
        self.assertEqual(data["total"], "5045.75")
        self.assertFalse(Order.objects.exists())

    def test_charges_off(self):
        self.client.patch("/api/wallet/", {"simulate_charges": False}, format="json")
        self.order()
        self.assertEqual(self.wallet().balance, D("995000.00"))

    def test_market_order_queued_when_closed(self):
        self.market.is_open = False
        self.assertEqual(self.order().data["status"], "PENDING")
        self.assertGreater(self.wallet().reserved, 0)
        self.market.is_open = True
        cache.clear()
        self.client.get("/api/trading/orders/")
        self.assertEqual(Order.objects.get().status, "EXECUTED")

    def test_limit_buy_waits_then_fills(self):
        self.order(order_type="LIMIT", limit_price="450")
        self.assertEqual(Order.objects.get().status, "PENDING")
        self.set_price("NABIL", "440")
        self.client.get("/api/market/stocks/")  # new prices trigger the check
        self.assertEqual(Order.objects.get().status, "EXECUTED")
        self.assertEqual(Trade.objects.get().price, D("440"))
        self.assertEqual(self.wallet().reserved, 0)

    def test_limit_sell_reserves_shares(self):
        self.order()
        self.assertEqual(self.order("sell", order_type="LIMIT", limit_price="550").data["status"], "PENDING")
        self.assertEqual(self.order("sell").status_code, 400)  # already committed
        self.set_price("NABIL", "550")
        self.client.get("/api/portfolio/")
        self.assertFalse(self.user.holdings.exists())

    def test_edit_and_cancel(self):
        pk = self.order(order_type="LIMIT", limit_price="450").data["id"]
        first = self.wallet().reserved
        url = f"/api/trading/orders/{pk}/"
        self.assertEqual(self.client.patch(url, {"quantity": 20}, format="json").status_code, 200)
        self.assertGreater(self.wallet().reserved, first)
        reserved = self.wallet().reserved
        self.assertEqual(self.client.patch(url, {"quantity": 100000}, format="json").status_code, 400)
        self.assertEqual(self.wallet().reserved, reserved)  # failed edit changes nothing
        self.assertEqual(self.client.delete(url).data["status"], "CANCELLED")
        self.assertEqual(self.wallet().reserved, 0)
        self.assertEqual(self.client.delete(url).status_code, 400)

    def test_reservation_too_small_stays_pending(self):
        self.market.is_open = False
        self.order(quantity=1900)  # about 954,000
        self.market.is_open = True
        self.set_price("NABIL", "600")
        self.client.get("/api/trading/orders/")
        order = Order.objects.get()
        self.assertEqual(order.status, "PENDING")
        self.assertIn("Reservation", order.note)

    def test_invalid_orders_and_isolation(self):
        self.assertEqual(self.order(quantity=0).status_code, 400)
        self.assertEqual(self.order(quantity=999999).status_code, 400)
        self.assertEqual(self.order("sell").status_code, 400)
        self.assertEqual(self.order(order_type="LIMIT", limit_price="-1").status_code, 400)
        bad = self.client.post("/api/trading/buy/", {"symbol": "NOPE", "quantity": 1}, format="json")
        self.assertEqual(bad.status_code, 404)
        pk = self.order(order_type="LIMIT", limit_price="100").data["id"]
        self.client.force_authenticate(User.objects.create_user("sita", password="Str0ng-pass-99"))
        self.assertEqual(self.client.get(f"/api/trading/orders/{pk}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/trading/orders/{pk}/").status_code, 404)

    def test_no_duplicate_execution(self):
        from apps.trading import engine
        pk = self.order().data["id"]
        engine.try_execute(pk)
        engine.process_pending()
        self.assertEqual(Trade.objects.count(), 1)
