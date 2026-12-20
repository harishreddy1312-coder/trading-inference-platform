import hashlib
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.cache import redis_client
from app.config import settings
from app.models.predictor import get_predictor
from app.schemas import Prediction, TickFeatures

logging.basicConfig(level=settings.log_level)
log = logging.getLogger("inference_api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await redis_client.init(settings.redis_url)
    get_predictor(settings.model_path)  # warm the model
    log.info("Inference API ready (cache backend: %s)", redis_client.backend())
    yield
    await redis_client.close()


app = FastAPI(title="Trading Inference API", version="1.0.0", lifespan=lifespan)


def _cache_key(f: TickFeatures) -> str:
    raw = f"{f.symbol}|{round(f.price, 2)}|{round(f.volume, 0)}|{round(f.spread, 4)}|{round(f.volatility, 4)}"
    return "pred:" + hashlib.sha1(raw.encode()).hexdigest()


@app.get("/health")
async def health():
    ok = await redis_client.ping()
    if not ok:
        raise HTTPException(status_code=503, detail="cache backend unavailable")
    return {"status": "ok", "cache_backend": redis_client.backend()}


@app.post("/predict", response_model=Prediction)
async def predict(features: TickFeatures):
    t0 = time.perf_counter()
    key = _cache_key(features)
    cached = await redis_client.get_json(key)
    if cached:
        return Prediction(
            symbol=features.symbol,
            signal=cached["signal"],
            score=cached["score"],
            cached=True,
            latency_ms=(time.perf_counter() - t0) * 1000,
        )

    predictor = get_predictor(settings.model_path)
    signal, score = predictor.predict(
        features.price, features.volume, features.spread, features.volatility
    )
    await redis_client.set_json(
        key, {"signal": signal, "score": score}, ttl=settings.cache_ttl_seconds
    )
    return Prediction(
        symbol=features.symbol,
        signal=signal,
        score=score,
        cached=False,
        latency_ms=(time.perf_counter() - t0) * 1000,
    )
