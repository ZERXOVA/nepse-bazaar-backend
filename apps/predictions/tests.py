from datetime import date, timedelta
from unittest.mock import patch

from config.test_utils import MarketTestCase


def fake_csv(days):
    rows = ["time,symbol,open,close,high,low,volume,category"]
    for i in range(days):
        price = 500 + i % 7
        day = date(2026, 1, 1) + timedelta(days=i)
        rows.append(f"{day},NABIL,{price},{price + 1},{price + 2},{price - 1},{1000 + i},stock")
    return "\n".join(rows)


class PredictionTests(MarketTestCase):
    def test_prediction(self):
        with patch("services.ohlc.fetch_text", return_value=fake_csv(100)):
            response = self.client.get("/api/predictions/NABIL/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(response.data["data"]["direction"], ("UP", "DOWN"))

    def test_short_history(self):
        with patch("services.ohlc.fetch_text", return_value=fake_csv(10)):
            self.assertEqual(self.client.get("/api/predictions/NABIL/").status_code, 404)

    def test_stock_list(self):
        symbols = [s["symbol"] for s in self.client.get("/api/predictions/stocks/").data["data"]]
        self.assertEqual(symbols, ["ADBL", "NABIL"])

    def test_login_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/predictions/NABIL/").status_code, 401)
