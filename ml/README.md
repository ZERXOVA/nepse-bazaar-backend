# ML: next-day UP/DOWN with Random Forest

Put this `ml/` folder in the backend root (next to `manage.py`).

Retrain (needs internet, takes a few minutes, run from the backend root):

    python -m ml.train

| File | Purpose |
|---|---|
| `features.py` | CSV parsing, EMA 9/21, RSI, volume features (used by training and Django) |
| `train.py` | Downloads data, tests on the last 250 trading days, then trains on all data |
| `model/rf_model.joblib` | Trained model |
| `model/metrics.json` | Test scores and feature importance |

Target: UP if the next close is higher than today's, otherwise DOWN (includes unchanged).
Data: adjusted prices from the same GitHub repository as the candlestick chart.

The test scores show very little predictive power. Treat the output as a learning demo.
Only load `.joblib` files that you trained yourself or trust, because loading one can run code.
