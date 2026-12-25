from decimal import Decimal as D

from config.test_utils import MarketTestCase


class WalletTests(MarketTestCase):
    def test_initial_deposit_reset(self):
        self.assertEqual(self.wallet().balance, D("1000000"))
        self.client.post("/api/wallet/deposit/", {"amount": "500"}, format="json")
        self.assertEqual(self.wallet().balance, D("1000500"))
        bad = self.client.post("/api/wallet/deposit/", {"amount": "-5"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.order()
        self.order(order_type="LIMIT", limit_price="100")
        self.client.post("/api/wallet/reset/")
        self.assertEqual((self.wallet().balance, self.wallet().reserved), (D("1000000"), 0))
        self.assertFalse(self.user.holdings.exists())
        self.assertEqual(self.client.get("/api/wallet/transactions/").data["count"], 4)

    def test_withdraw_only_available_cash(self):
        self.order(order_type="LIMIT", limit_price="100")  # reserves cash
        available = self.wallet().available
        url = "/api/wallet/withdraw/"
        self.assertEqual(self.client.post(url, {"amount": str(available + 1)}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"amount": str(available)}, format="json").status_code, 200)
        self.assertEqual(self.wallet().available, 0)
