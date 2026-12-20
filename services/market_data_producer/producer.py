"""Simulates a real-time market data feed, publishing tick JSON to Kafka."""
import json
import logging
import os
import random
import time

from confluent_kafka import Producer

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("producer")

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
TOPIC = os.getenv("KAFKA_TICKS_TOPIC", "market.ticks")
SYMBOLS = ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOG", "META"]
STATE = {s: random.uniform(80, 500) for s in SYMBOLS}


def _tick(symbol: str) -> dict:
    # random walk price
    STATE[symbol] *= 1 + random.gauss(0, 0.0008)
    return {
        "symbol": symbol,
        "price": round(STATE[symbol], 4),
        "volume": round(random.lognormvariate(8, 1.1), 2),
        "spread": round(random.uniform(0.005, 0.08), 4),
        "volatility": round(random.uniform(0.002, 0.04), 4),
        "ts": time.time(),
    }


def _delivery(err, msg):
    if err:
        log.warning("delivery failed: %s", err)


def main() -> None:
    producer = Producer({"bootstrap.servers": BOOTSTRAP, "linger.ms": 5})
    log.info("Publishing to %s on %s", TOPIC, BOOTSTRAP)
    while True:
        tick = _tick(random.choice(SYMBOLS))
        producer.produce(TOPIC, key=tick["symbol"], value=json.dumps(tick), callback=_delivery)
        producer.poll(0)
        time.sleep(random.uniform(0.02, 0.15))


if __name__ == "__main__":
    main()
