"""Uses the same GitHub OHLCV source as the candlestick chart, plus the model in ml/."""
import json
from datetime import date
from functools import lru_cache

import joblib
from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import NotFound

from ml.features import EXCLUDED_SECTORS, FEATURES, MIN_ROWS, add_features, csv_path, parse_csv
from services import market_data, ohlc
from services.cache import market_cache as mc

MODEL_DIR = settings.BASE_DIR / "ml" / "model"
OLD_AFTER_DAYS = 10  # longer than a normal holiday break


@lru_cache(maxsize=1)
def load_model():
    """Loaded once, then kept in memory."""
    try:
        model = joblib.load(MODEL_DIR / "rf_model.joblib")
        info = json.loads((MODEL_DIR / "metrics.json").read_text())
    except FileNotFoundError:
        raise market_data.ServiceUnavailable("The model is not trained yet. Run: python -m ml.train")
    model.n_jobs = 1  # one row at a time does not need parallel workers
    return model, info


def supported_stocks():
    result = market_data.stocks()
    sector_of = market_data.sector_of()
    rows = [{"symbol": s["symbol"], "name": s["name"], "sector": sector_of.get(s["symbol"])}
            for s in result["data"].values() if sector_of.get(s["symbol"]) not in EXCLUDED_SECTORS]
    return result, sorted(rows, key=lambda row: row["symbol"])


def _calculate(symbol, model):
    """None means there is not enough history for this stock."""
    df = parse_csv(ohlc.fetch_text(csv_path(symbol)))
    if len(df) < MIN_ROWS:
        return None
    last = add_features(df).iloc[[-1]]
    if last[FEATURES].isna().any(axis=None):
        return None
    probability = dict(zip(model.classes_, model.predict_proba(last[FEATURES])[0]))
    up = float(probability.get(1, 0))
    row = last.iloc[0]
    return {
        "direction": "UP" if up > 0.5 else "DOWN",
        "up_probability": round(up, 4),
        "data_date": row["date"],
        "close": round(float(row["close"]), 2),
        "ema9": round(float(row["ema9"]), 2),
        "ema21": round(float(row["ema21"]), 2),
        "rsi": round(float(row["rsi14"]), 2),
        "volume": int(row["volume"]),
        "volume_vs_average": round(float(row["volume"] / df["volume"].tail(20).mean()), 2)
        if df["volume"].tail(20).sum() else 0,
    }


def predict(symbol):
    if not ohlc.SYMBOL.match(symbol):
        raise NotFound("Stock not found.")
    if market_data.sector_of().get(symbol) in EXCLUDED_SECTORS:
        raise NotFound("Predictions are available for company shares only.")
    model, info = load_model()
    try:
        # Only the small result is cached, not the whole CSV file.
        result = mc.get_cached(f"prediction:{symbol}", ohlc.TTL, lambda: _calculate(symbol, model))
    except mc.MarketDataUnavailable:
        raise market_data.ServiceUnavailable()
    if result["data"] is None:
        raise NotFound(f"Not enough price history to predict {symbol}.")
    age = timezone.localdate() - date.fromisoformat(result["data"]["data_date"])
    data = {**result["data"], "old_data": age.days > OLD_AFTER_DAYS,
            "model": {key: info[key] for key in ("accuracy", "baseline_accuracy", "trained_until", "test_from")}}
    return result, data
