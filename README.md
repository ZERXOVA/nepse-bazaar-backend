# AI-Assisted Virtual NEPSE Trading: Backend

Virtual-money NEPSE trading simulator built with Django REST Framework.

## Run on your computer
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
API: http://localhost:8000/api/ . Admin: http://localhost:8000/admin/
With `DATABASE_URL` empty it uses SQLite. For PostgreSQL, set `DATABASE_URL`.
Run tests with `python manage.py test apps` (no internet needed).

## Deploy on Render
1. Push this folder to GitHub.
2. Create a PostgreSQL database and a Web Service.
3. Build command: `./build.sh`. Start command: `gunicorn config.wsgi:application`. Health check: `/api/health/`
4. Environment variables: `SECRET_KEY` (long random text), `DEBUG=False`, `DATABASE_URL` (from the database),
   `CORS_ALLOWED_ORIGINS=https://your-app.vercel.app`, `CSRF_TRUSTED_ORIGINS=https://your-service.onrender.com`,
   and for the admin user `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`.

## How it fits together
`views` (API) -> `engine.py` / `services.py` (rules) -> `models` (database).
Market data: `services/yonepse` -> `services/cache` -> `services/market_data.py`.
To change provider, rewrite `market_data.py` and keep its return format.

## Database
- User 1-1 Wallet 1-many WalletTransaction
- User 1-many Order 1-1 Trade, and Order 1-many OrderHistory
- User 1-many Holding and WatchlistItem (one row per symbol)
- Announcement: your own notices

## API (all start with /api/)
Send `Authorization: Bearer <access>` except for auth, market, company, announcement and health.

| Method | Path | Notes |
|---|---|---|
| POST | auth/register/ | username, email, password |
| POST | auth/login/, auth/token/refresh/ | returns JWT |
| POST | auth/logout/ | refresh |
| POST | auth/change-password/ | old_password, new_password |
| POST | trading/preview/ | estimate charges, creates no order |
| GET, PATCH, DELETE | auth/me/ | DELETE needs password |
| GET | market/stocks/ | ?search= &sector= &page= &limit= |
| GET | market/stocks/{symbol}/, status/, indices/, sectors/, summary/ | under market/ |
| GET | market/gainers/ (or gainer/), market/losers/ | calculated from live prices |
| GET | market/ohlc/{symbol}/ | daily open, high, low, close for candlesticks |
| POST | wallet/withdraw/ | amount, only available cash |
| GET | market/depth/ | supply and demand |
| GET | market/history/{symbol}/ | ?months=1-12 |
| GET | companies/, companies/{symbol}/, companies/{symbol}/financials/ | |
| GET | ipo/, dividends/, notices/, disclosures/ | |
| GET, PATCH | wallet/ | PATCH simulate_charges |
| GET | wallet/transactions/ | |
| POST | wallet/deposit/, wallet/reset/ | deposit: amount |
| POST | trading/buy/, trading/sell/ | symbol, quantity, order_type MARKET or LIMIT, limit_price |
| GET | trading/orders/, trading/history/ | ?status= &symbol= |
| GET, PATCH, DELETE | trading/orders/{id}/ | PATCH edits, DELETE cancels |
| GET | portfolio/, portfolio/holdings/, portfolio/holdings/{symbol}/, portfolio/performance/ | |
| GET, POST | watchlist/ | POST symbol |
| POST, DELETE | watchlist/{symbol}/ | |
| GET | analytics/overview/, performance/, allocation/, risk/, stocks/, trading-behaviour/ | under analytics/ |
| GET | reports/portfolio/, trading/, pnl/, wallet/, monthly/, stocks/{symbol}/ | under reports/ |
| GET | reports/export/pdf/, reports/export/csv/ | ?type=portfolio, trading, pnl, wallet or monthly |
| GET | health/ | |

## Trading rules
- Placing an order reserves cash (buy) or shares (sell).
- Market orders wait while NEPSE is closed. Set `SIMULATE_MARKET_OPEN=True` to demonstrate anyway.
- Limit orders are Good Till Cancelled and fill at the latest price once it is at or better than the limit,
  including when only a cached price is available.
- A queued market buy may use extra free cash if the price rose. If still not enough, it stays pending with a note.
- Full fills only. Only pending orders can be edited or cancelled.
- The charges ON/OFF setting is stored on each order when placed (and refreshed when edited).
- Average price includes buying charges.
- Wallet reset keeps old history, but portfolio statistics start again.

## Charges
**Educational simulation rates, not official NEPSE rates:** commission 0.40%, SEBON 0.015%,
DP Rs 25 per order, capital gains tax 7.5% on profit. Edit `TRADING_CHARGES` in `config/settings.py`.

## Limitations
- No background worker. Pending orders are checked when prices refresh or a user opens their wallet,
  orders or portfolio. You can also run `python manage.py process_orders`.
- Market data is cached for 1 hour, so prices are not real time.
- The cache is per process and is lost on restart. Keep one Gunicorn worker (the default).
- Supply and demand may be empty when the source has no data.
- Money records are read-only in the admin, so deactivate a user there instead of deleting one with trades.
