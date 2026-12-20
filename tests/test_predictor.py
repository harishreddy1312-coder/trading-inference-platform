import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "inference_api"))


def test_predictor_returns_valid_signal(tmp_path, monkeypatch):
    # Train a tiny model into tmp_path then load via predictor
    import joblib
    import numpy as np
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    X = np.random.default_rng(0).normal(size=(200, 4))
    y = np.random.default_rng(1).integers(-1, 2, size=200)
    pipe = Pipeline([("s", StandardScaler()), ("c", GradientBoostingClassifier(n_estimators=10))])
    pipe.fit(X, y)
    model_file = tmp_path / "model.joblib"
    joblib.dump(pipe, model_file)

    from app.models.predictor import Predictor  # type: ignore

    p = Predictor(str(model_file))
    signal, score = p.predict(100.0, 10000.0, 0.02, 0.01)
    assert signal in {"BUY", "SELL", "HOLD"}
    assert 0.0 <= score <= 1.0


def test_fix_message_format():
    sys.path.insert(0, str(ROOT / "services" / "fix_gateway"))
    from fix_client import build_order  # type: ignore

    raw = build_order({"symbol": "AAPL", "side": "BUY", "score": 0.9, "price": 192.5, "ts": 1.0})
    text = raw.replace(b"\x01", b"|").decode()
    assert "8=FIX.4.4|" in text
    assert "35=D|" in text
    assert "55=AAPL|" in text
    assert "54=1|" in text  # BUY
