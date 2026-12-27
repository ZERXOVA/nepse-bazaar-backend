# NEPSE Bazaar — Backend

REST API for a virtual-money NEPSE (Nepal Stock Exchange) trading simulator, with a machine-learning demo that predicts next-day price direction.

> **For education only.** No real money is traded, and nothing here is financial advice.

## Features

- **Accounts:** registration and JWT authentication
- **Trading:** virtual wallet, market and limit orders, configurable simulated charges
- **Portfolio:** holdings, watchlist, analytics, PDF and CSV reports
- **Market data:** live prices, indices, company details and historical charts
- **Predictions:** Random Forest UP/DOWN estimate for company shares
- **Admin:** dashboard powered by django-unfold

## Tech stack

Python 3.12 · Django 5.2 · Django REST Framework · Simple JWT · scikit-learn · pandas · SQLite (local) / PostgreSQL (production)

## Getting started

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file next to `manage.py`:

```env
DEBUG=True
SECRET_KEY=change-me-to-a-long-random-string
DATABASE_URL=
CORS_ALLOWED_ORIGINS=http://localhost:3000
SIMULATE_MARKET_OPEN=False
```

Then start the server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

| Service | URL |
|---|---|
| API | http://localhost:8000/api/ |
| Admin | http://localhost:8000/admin/ |
| Health check | http://localhost:8000/api/health/ |

## Project structure

```text
backend/
├── apps/          # accounts, market, trading, wallet, portfolio, predictions, ...
├── config/        # settings and root URLs
├── services/      # market data sources and caching
├── ml/            # features, training script and trained model
├── templates/     # admin templates
├── static/        # admin styles
└── manage.py
```

## API overview

All paths start with `/api/`. Protected routes need `Authorization: Bearer <access_token>`.

| Area | Main endpoints |
|---|---|
| Auth | `auth/register/`, `auth/login/`, `auth/token/refresh/`, `auth/logout/`, `auth/me/`, `auth/change-password/` |
| Market (public) | `market/stocks/`, `market/indices/`, `market/status/`, `market/ohlc/{symbol}/`, `market/history/{symbol}/`, `market/depth/` |
| Companies (public) | `companies/`, `companies/{symbol}/`, `companies/{symbol}/financials/` |
| News (public) | `ipo/`, `dividends/`, `notices/`, `disclosures/` |
| Wallet | `wallet/`, `wallet/transactions/`, `wallet/deposit/`, `wallet/withdraw/`, `wallet/reset/` |
| Trading | `trading/preview/`, `trading/buy/`, `trading/sell/`, `trading/orders/`, `trading/history/` |
| Portfolio | `portfolio/`, `portfolio/holdings/`, `portfolio/performance/`, `watchlist/` |
| Insights | `analytics/…`, `reports/…`, `reports/export/pdf/`, `reports/export/csv/` |
| Predictions | `predictions/stocks/`, `predictions/{symbol}/` |

## Prediction model

| Item | Detail |
|---|---|
| Algorithm | Random Forest classifier |
| Inputs | Returns, candle shape, EMA 9, EMA 21, RSI 14, volume |
| Target | UP if the next close is higher, otherwise DOWN |
| Data | Adjusted daily OHLCV prices |
| Test accuracy | 54.1% (always guessing DOWN: 57.6%), ROC AUC 0.518 |

The model has **very little predictive power** and is a learning demonstration. Scores were measured on the 250 trading days from 2025-11-23.

To retrain (internet required):

```bash
python -m ml.train
```

New scores are saved to `ml/model/metrics.json`. Update the table above after retraining.

## Trading rules

- An order reserves cash (buy) or shares (sell). Orders fill in full, and only pending orders can be changed.
- Market orders wait while NEPSE is closed. Set `SIMULATE_MARKET_OPEN=True` for demonstrations.
- Limit orders stay active until filled or cancelled.
- Default charges are **simulation rates, not official**: commission 0.40%, SEBON 0.015%, DP Rs 25 per order, capital gains tax 7.5% on profit. Edit `TRADING_CHARGES` in `config/settings.py`.

## Testing

```bash
python manage.py test apps
```

## Deployment (Render)

1. Create a PostgreSQL database and a Web Service.
2. Set the build command to `./build.sh`, the start command to `gunicorn config.wsgi:application` and the health check to `/api/health/`.
3. Set `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`.
4. Optional admin account: `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`.

## Data sources

- Live market data: [Shubhamnpk/yonepse](https://github.com/Shubhamnpk/yonepse)
- Historical OHLCV: [menaceXnadin/nepse-historical-market-data-csv](https://github.com/menaceXnadin/nepse-historical-market-data-csv)

Both are unofficial sources.

## Limitations

- Prices are cached for up to 1 hour, so they are not real time.
- There is no background worker. Run `python manage.py process_orders` to recheck pending orders manually.
- The cache is per process and is cleared on restart. Use one Gunicorn worker.
