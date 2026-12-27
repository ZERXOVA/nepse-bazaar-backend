"""Train the Random Forest. Run from the backend folder:  python -m ml.train"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import django
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from ml.features import EXCLUDED_SECTORS, FEATURES, MIN_ROWS, add_features, csv_path, parse_csv  # noqa: E402
from services import market_data, ohlc  # noqa: E402  (your existing data source)

MODEL_DIR = Path(__file__).resolve().parent / "model"
TEST_DAYS = 250  # about one trading year, kept unseen for the honest score


def load_stock(symbol):
    """Features and next-day answer for one stock, or None if there is too little data."""
    try:
        df = add_features(parse_csv(ohlc.fetch_text(csv_path(symbol))))
    except Exception as error:  # one broken download must not stop the training
        print(f"Skipped {symbol}: {error}")
        return None
    next_close = df["close"].shift(-1)
    df["target"] = (next_close > df["close"]).astype(int)  # 1 = UP, 0 = DOWN or unchanged
    df = df[next_close.notna()].iloc[MIN_ROWS:]  # last day has no answer yet
    return df[["date", "target", *FEATURES]].dropna() if len(df) else None


def new_model():
    # Shallow trees and big leaves: less overfitting and a small model file.
    return RandomForestClassifier(n_estimators=150, max_depth=8, min_samples_leaf=200,
                                  class_weight="balanced",
                                  n_jobs=-1, random_state=42)


def main():
    sectors = market_data.sectors()["data"]
    symbols = sorted({row["symbol"] for name, rows in sectors.items()
                      if name not in EXCLUDED_SECTORS for row in rows})
    print(f"Downloading {len(symbols)} stocks...")
    with ThreadPoolExecutor(8) as pool:
        frames = [f for f in pool.map(load_stock, symbols) if f is not None and len(f)]
    data = pd.concat(frames, ignore_index=True).sort_values("date", kind="stable")

    # Split by date, never randomly: train on the past, test on the future.
    cutoff = sorted(data["date"].unique())[-TEST_DAYS]
    train, test = data[data["date"] < cutoff], data[data["date"] >= cutoff]
    model = new_model().fit(train[FEATURES], train["target"])
    predicted = model.predict(test[FEATURES])
    probability = model.predict_proba(test[FEATURES])[:, 1]
    majority = int(train["target"].mean() > 0.5)
    info = {
        "trained_until": data["date"].iloc[-1],
        "test_from": cutoff,
        "stocks": len(frames),
        "rows": len(data),
        "accuracy": round(accuracy_score(test["target"], predicted), 4),
        "baseline_accuracy": round(float((test["target"] == majority).mean()), 4),
        "balanced_accuracy": round(balanced_accuracy_score(test["target"], predicted), 4),
        "roc_auc": round(roc_auc_score(test["target"], probability), 4),
        "up_share_predicted": round(float(predicted.mean()), 4),
    }

    final = new_model().fit(data[FEATURES], data["target"])  # use all data for the app
    info["importance"] = {n: round(float(v), 4) for n, v in zip(FEATURES, final.feature_importances_)}
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(final, MODEL_DIR / "rf_model.joblib", compress=3)
    (MODEL_DIR / "metrics.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
