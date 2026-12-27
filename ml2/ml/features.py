"""Feature preparation. Training and the Django app both use this file,
so the model always sees features built the same way."""
import csv
import io

import numpy as np
import pandas as pd

# Funds, bonds and promoter shares behave differently from ordinary company shares.
EXCLUDED_SECTORS = {"Corporate Debenture", "Government Bond", "Mutual Fund", "Promotor Share"}
MIN_ROWS = 60  # days needed before EMA and RSI are reliable
COLUMNS = ("open", "high", "low", "close", "volume")
FEATURES = [
    "return_1d", "return_5d", "day_range", "day_body",
    "close_vs_ema9", "close_vs_ema21", "ema9_vs_ema21", "rsi14",
    "volume_change", "volume_vs_avg20",
]


def csv_path(symbol):
    """Adjusted prices: bonus and rights shares do not look like price crashes."""
    return f"data/stock/adjusted/{symbol.replace('/', '_')}_adjusted.csv"


def parse_csv(text):
    """CSV text -> one clean OHLCV row per date, oldest first. Bad rows are skipped."""
    days = {}
    for row in csv.DictReader(io.StringIO(text)):
        try:
            values = {key: float(row[key]) for key in COLUMNS}
        except (KeyError, TypeError, ValueError):
            continue
        if min(values[k] for k in COLUMNS[:4]) > 0 and values["volume"] >= 0:
            days[row["time"]] = {"date": row["time"], **values}
    return pd.DataFrame([days[d] for d in sorted(days)], columns=["date", *COLUMNS])


def rsi(close, period=14):
    """Wilder's RSI, from 0 to 100."""
    change = close.diff()
    gain = change.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-change.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    total = gain + loss
    return (100 * gain / total.where(total != 0)).fillna(50)  # 50 = no movement


def add_features(df):
    """Add indicator columns. Each row uses only that day and earlier days."""
    df = df.copy()
    close, volume = df["close"], df["volume"]
    df["ema9"] = close.ewm(span=9, adjust=False).mean()
    df["ema21"] = close.ewm(span=21, adjust=False).mean()
    df["return_1d"] = close.pct_change()
    df["return_5d"] = close.pct_change(5)
    df["day_range"] = (df["high"] - df["low"]) / close
    df["day_body"] = (close - df["open"]) / df["open"]
    df["close_vs_ema9"] = close / df["ema9"] - 1
    df["close_vs_ema21"] = close / df["ema21"] - 1
    df["ema9_vs_ema21"] = df["ema9"] / df["ema21"] - 1
    df["rsi14"] = rsi(close)
    log_volume = np.log1p(volume)  # log keeps huge trading days from dominating
    df["volume_change"] = log_volume.diff()
    df["volume_vs_avg20"] = log_volume - np.log1p(volume.rolling(20).mean())
    return df
