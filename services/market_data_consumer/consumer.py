"""Consumes ticks from Kafka, calls the inference API, publishes signals."""
import json
import logging
import os
import time

import httpx
from confluent_kafka import Consumer, Producer

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("consumer")

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
TICKS_TOPIC = os.getenv("KAFKA_TICKS_TOPIC", "market.ticks")
SIGNALS_TOPIC = os.getenv("KAFKA_SIGNALS_TOPIC", "trading.signals")
API = os.getenv("INFERENCE_API_URL", "http://localhost:8000")


def main() -> None:
    consumer = Consumer({
        "bootstrap.servers": BOOTSTRAP,
        "group.id": "signal-generator",
        "auto.offset.reset": "latest",
        "enable.auto.commit": True,
    })
    consumer.subscribe([TICKS_TOPIC])
    producer = Producer({"bootstrap.servers": BOOTSTRAP, "linger.ms": 5})

    # wait for API
    for _ in range(30):
        try:
            if httpx.get(f"{API}/health", timeout=2).status_code == 200:
                break
        except Exception:
            time.sleep(1)

    client = httpx.Client(timeout=2.0)
    log.info("Consumer ready; topic=%s api=%s", TICKS_TOPIC, API)

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                log.warning("kafka error: %s", msg.error())
                continue
            tick = json.loads(msg.value())
            try:
                resp = client.post(f"{API}/predict", json={
                    "symbol": tick["symbol"],
                    "price": tick["price"],
                    "volume": tick["volume"],
                    "spread": tick["spread"],
                    "volatility": tick["volatility"],
                })
                resp.raise_for_status()
                pred = resp.json()
            except Exception as e:  # noqa: BLE001
                log.warning("inference call failed: %s", e)
                continue

            if pred["signal"] in ("BUY", "SELL"):
                signal = {
                    "symbol": tick["symbol"],
                    "side": pred["signal"],
                    "score": pred["score"],
                    "price": tick["price"],
                    "ts": time.time(),
                }
                producer.produce(SIGNALS_TOPIC, key=tick["symbol"], value=json.dumps(signal))
                producer.poll(0)
                log.info("signal %s %s @ %.2f (score=%.3f, lat=%.2fms)",
                         signal["side"], signal["symbol"], signal["price"],
                         signal["score"], pred["latency_ms"])
    finally:
        consumer.close()
        client.close()


if __name__ == "__main__":
    main()
