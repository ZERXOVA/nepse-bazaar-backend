from config.test_utils import MarketTestCase


class ReportAndPortfolioTests(MarketTestCase):
    def test_portfolio_analytics_reports(self):
        self.order()
        self.client.post("/api/watchlist/NABIL/")
        self.assertEqual(len(self.client.get("/api/watchlist/").data), 1)
        self.set_price("NABIL", "600")
        row = self.client.get("/api/portfolio/holdings/NABIL/").data
        self.assertEqual(str(row["average_price"]), "504.58")
        self.assertEqual(str(row["unrealized_pnl"]), "954.25")
        self.order("sell", quantity=5)
        for name in ("overview", "performance", "allocation", "risk", "stocks", "trading-behaviour"):
            self.assertEqual(self.client.get(f"/api/analytics/{name}/").status_code, 200, name)
        for name in ("portfolio", "trading", "pnl", "wallet", "monthly", "stocks/NABIL"):
            self.assertEqual(self.client.get(f"/api/reports/{name}/").status_code, 200, name)
        for name in ("portfolio", "trading", "pnl", "wallet", "monthly"):
            pdf = self.client.get(f"/api/reports/export/pdf/?type={name}")
            self.assertTrue(pdf.content.startswith(b"%PDF"))
            self.assertEqual(self.client.get(f"/api/reports/export/csv/?type={name}")["Content-Type"], "text/csv")

    def test_admin_pages(self):
        self.order()
        self.user.is_staff = self.user.is_superuser = True
        self.user.save()
        self.client.force_login(self.user)
        for url in ("", "auth/user/", "wallet/wallet/", "wallet/wallettransaction/", "trading/order/",
                    "trading/trade/", "trading/orderhistory/", "portfolio/holding/",
                    "watchlist/watchlistitem/", "announcements/announcement/"):
            self.assertEqual(self.client.get(f"/admin/{url}").status_code, 200, url)

    def test_date_range(self):
        self.order()
        self.order("sell", quantity=5)
        for name in ("trading", "wallet", "pnl"):
            url = f"/api/reports/{name}/"
            self.assertTrue(self.client.get(url + "?from=2000-01-01").data["rows"], name)
            self.assertEqual(self.client.get(url + "?to=2000-01-01").data["rows"], [], name)
            self.assertEqual(self.client.get(url + "?from=bad").status_code, 400)
            self.assertEqual(self.client.get(url + "?from=2001-01-02&to=2001-01-01").status_code, 400)
            for kind in ("pdf", "csv"):
                for start in ("2000-01-01", "2999-01-01"):
                    response = self.client.get(f"/api/reports/export/{kind}/?type={name}&from={start}")
                    self.assertEqual(response.status_code, 200, (name, kind, start))
