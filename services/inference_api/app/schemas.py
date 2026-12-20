from pydantic import BaseModel, Field


class TickFeatures(BaseModel):
    symbol: str = Field(..., examples=["AAPL"])
    price: float
    volume: float
    spread: float
    volatility: float


class Prediction(BaseModel):
    symbol: str
    signal: str  # "BUY" | "SELL" | "HOLD"
    score: float
    cached: bool = False
    latency_ms: float
