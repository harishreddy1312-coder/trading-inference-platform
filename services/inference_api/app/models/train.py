"""Train a toy trading signal classifier and save it as joblib.

Features: price, volume, spread, volatility -> label in {-1 (SELL), 0 (HOLD), 1 (BUY)}.
This is illustrative, not a real alpha model.
"""
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(42)
N = 10_000

price = rng.uniform(50, 500, N)
volume = rng.lognormal(mean=8, sigma=1.2, size=N)
spread = rng.uniform(0.005, 0.1, N)
volatility = rng.uniform(0.001, 0.05, N)

momentum = (volume / volume.mean()) * (1 / (spread + 1e-6)) * (volatility - 0.02)
noise = rng.normal(0, 0.5, N)
score = momentum + noise

y = np.where(score > np.quantile(score, 0.66), 1,
             np.where(score < np.quantile(score, 0.33), -1, 0))

X = np.column_stack([price, volume, spread, volatility])

pipe = Pipeline([
    ("scale", StandardScaler()),
    ("clf", GradientBoostingClassifier(n_estimators=120, max_depth=3, random_state=42)),
])
pipe.fit(X, y)
print(f"Train accuracy: {pipe.score(X, y):.3f}")

out = Path(__file__).parent / "model.joblib"
joblib.dump(pipe, out)
print(f"Saved model -> {out}")
