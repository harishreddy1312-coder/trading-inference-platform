from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

LABELS = {-1: "SELL", 0: "HOLD", 1: "BUY"}


class Predictor:
    def __init__(self, model_path: str):
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(
                f"Model not found at {path}. Run: python services/inference_api/app/models/train.py"
            )
        self.model = joblib.load(path)

    def predict(self, price: float, volume: float, spread: float, volatility: float) -> tuple[str, float]:
        x = np.array([[price, volume, spread, volatility]])
        pred = int(self.model.predict(x)[0])
        proba = float(self.model.predict_proba(x).max())
        return LABELS[pred], proba


@lru_cache(maxsize=1)
def get_predictor(model_path: str) -> Predictor:
    return Predictor(model_path)
