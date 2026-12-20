"""Consumes trading signals and formats them as FIX 4.4 NewOrderSingle (35=D) messages.

In production this would open a TCP session to a broker's FIX endpoint, perform
Logon (35=A) with heartbeats, and manage sequence numbers. Here we build the
message with simplefix and print the raw FIX bytes so you can see it working.
"""
import itertools
import json
import logging
import os
from datetime import datetime, timezone

import simplefix
from confluent_kafka import Consumer

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("fix_gateway")

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
SIGNALS_TOPIC = os.getenv("KAFKA_SIGNALS_TOPIC", "trading.signals")
SENDER = os.getenv("FIX_SENDER_COMP_ID", "TRADER01")
TARGET = os.getenv("FIX_TARGET_COMP_ID", "BROKER")

SIDE_MAP = {"BUY": "1", "SELL": "2"}
_seq = itertools.count(1)


def build_order(signal: dict) -> bytes:
    msg = simplefix.FixMessage()
    msg.append_pair(8, "FIX.4.4")
    msg.append_pair(35, "D")  # NewOrderSingle
    msg.append_pair(49, SENDER)
    msg.append_pair(56, TARGET)
    msg.append_pair(34, next(_seq))
    msg.append_utc_timestamp(52, precision=3, header=True)
    msg.append_pair(11, f"ORD-{int(signal['ts']*1000)}-{signal['symbol']}")  # ClOrdID
    msg.append_pair(55, signal["symbol"])                                     # Symbol
    msg.append_pair(54, SIDE_MAP[signal["side"]])                             # Side
    msg.append_pair(38, 100)                                                  # OrderQty
    msg.append_pair(40, "2")                                                  # OrdType=Limit
    msg.append_pair(44, f"{signal['price']:.4f}")                             # Price
    msg.append_pair(59, "0")                                                  # TimeInForce=Day
    msg.append_pair(60, datetime.now(timezone.utc).strftime("%Y%m%d-%H:%M:%S.%f")[:-3])
    return msg.encode()


def main() -> None:
    consumer = Consumer({
        "bootstrap.servers": BOOTSTRAP,
        "group.id": "fix-gateway",
        "auto.offset.reset": "latest",
        "enable.auto.commit": True,
    })
    consumer.subscribe([SIGNALS_TOPIC])
    log.info("FIX gateway ready; topic=%s sender=%s target=%s", SIGNALS_TOPIC, SENDER, TARGET)

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None or msg.error():
                continue
            signal = json.loads(msg.value())
            fix_bytes = build_order(signal)
            # SOH (\x01) becomes | for human-readable logging
            log.info("FIX> %s", fix_bytes.replace(b"\x01", b"|").decode())
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
