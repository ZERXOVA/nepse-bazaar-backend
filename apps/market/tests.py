from unittest.mock import patch

from django.core.cache import cache

from config.test_utils import MarketTestCase
from services.yonepse import parsers


class MarketTests(MarketTestCase):
    def test_gainers_losers_depth(self):
        self.assertEqual(self.client.get("/api/market/gainers/").data["data"][0]["symbol"], "NABIL")
        self.assertEqual(self.client.get("/api/market/losers/").data["data"][0]["symbol"], "ADBL")
        self.assertEqual(self.client.get("/api/market/depth/").data["data"], {"supply": [], "demand": []})

    def test_stale_fallback_and_unavailable(self):
        self.client.get("/api/market/stocks/")
        key = "data:data/market/live.json"
        entry = cache.get(key)
        entry["at"] = entry["at"].replace(year=2000)
        cache.set(key, entry, None)
        self.market.broken = True
        self.assertTrue(self.client.get("/api/market/stocks/").data["stale"])
        cache.clear()
        self.assertEqual(self.client.get("/api/market/stocks/").status_code, 503)

    def test_symbol_with_slash(self):
        self.market.prices["ABC86/87"] = "100"
        self.assertEqual(self.client.get("/api/market/stocks/ABC86/87/").status_code, 200)
        self.assertEqual(self.client.post("/api/watchlist/ABC86/87/").status_code, 201)
        self.assertEqual(self.client.delete("/api/watchlist/ABC86/87/").status_code, 204)

    def test_parsers(self):
        rows = [{"symbol": "a", "ltp": "1,200.5"}, {"symbol": "B", "ltp": "bad"}]
        self.assertEqual(list(parsers.parse_live(rows)), ["A"])
        with self.assertRaises(ValueError):
            parsers.parse_live([])
        result = parsers.parse_dividends({"columns": ["symbol", "cash"], "symbols": ["X"], "records": [[0, "5"]]})
        self.assertEqual(result, [{"symbol": "X", "cash": "5"}])

    def test_ohlc(self):
        text = "time,symbol,open,close,high,low,volume,category\n2026-01-02,NABIL,2,3,4,1,9,stock\nbad,NABIL,x,1,1,1,1,stock\n"
        with patch("services.ohlc.fetch_text", return_value=text):
            data = self.client.get("/api/market/ohlc/NABIL/").data["data"]
        self.assertEqual(data, [{"date": "2026-01-02", "open": 2.0, "high": 4.0, "low": 1.0, "close": 3.0}])
        self.assertEqual(self.client.get("/api/market/ohlc/..%3Fx/").status_code, 404)
