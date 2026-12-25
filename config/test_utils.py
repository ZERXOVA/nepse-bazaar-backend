"""Fake market data so tests never use the internet."""
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.test import APITestCase


class FakeMarket:
    def __init__(self):
        self.prices = {"NABIL": "500", "ADBL": "300"}
        self.is_open = True
        self.broken = False

    def fetch(self, path):
        if self.broken:
            raise ConnectionError("provider down")
        name = path.split("/")[-1]
        if name == "live.json":
            return [{"symbol": s, "name": s, "ltp": p, "percent_change": "1.5" if s == "NABIL" else "-2",
                     "last_updated": "2026-01-01T12:00:00"} for s, p in self.prices.items()]
        if name == "status.json":
            return {"is_open": self.is_open}
        if name == "sector_codes.json":
            return {"Commercial Banks": [{"symbol": "NABIL"}, {"symbol": "ADBL"}]}
        if name == "supply_demand.json":
            return {"supplyList": [], "demandList": []}
        raise ConnectionError("not faked")


class MarketTestCase(APITestCase):
    def setUp(self):
        cache.clear()
        self.market = FakeMarket()
        patcher = patch("services.yonepse.client.fetch_json", self.market.fetch)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user = User.objects.create_user("ram", "ram@example.com", "Str0ng-pass-99")
        self.client.force_authenticate(self.user)

    def set_price(self, symbol, price):
        self.market.prices[symbol] = price
        cache.clear()  # pretend the cache expired

    def order(self, side="buy", quantity=10, **extra):
        return self.client.post(f"/api/trading/{side}/", {"symbol": "NABIL", "quantity": quantity, **extra},
                                format="json")

    def wallet(self):
        self.user.wallet.refresh_from_db()
        return self.user.wallet
