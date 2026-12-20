# Real-Time Algorithmic Trading Inference Platform

End-to-end, low-latency ML inference platform for quantitative trading signals.
Streams simulated market data through Kafka into a FastAPI inference service,
caches predictions in Redis, and emits FIX 4.4 order messages.

## Architecture

```
 ┌────────────────┐   ticks    ┌────────────────┐  predict  ┌────────────────┐
 │ Market Data    ├───Kafka───▶│ Consumer       ├──REST────▶│ Inference API  │
 │ Producer (sim) │  (ticks)   │ Worker         │           │ (FastAPI+ML)   │
 └────────────────┘            └──────┬─────────┘           └──────┬─────────┘
                                      │ signal                       │
                                      ▼                              ▼
                              ┌────────────────┐             ┌──────────────┐
                              │ FIX Gateway    │             │   Redis      │
                              │ (simplefix)    │             │ (cache)      │
                              └────────────────┘             └──────────────┘
```

## Quick start (local, Docker Compose)

```bash
# 1. Train the baseline model (writes services/inference_api/app/models/model.joblib)
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python services/inference_api/app/models/train.py

# 2. Bring up the stack
docker compose up --build

# 3. Hit the API
curl http://localhost:8000/health
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"symbol":"AAPL","price":192.5,"volume":12000,"spread":0.02,"volatility":0.015}'
```

The producer begins streaming simulated ticks into Kafka automatically.
The consumer logs predictions and forwards buy/sell signals to the FIX gateway,
which prints FIX 4.4 NewOrderSingle messages to stdout.

## Project layout

```
services/
  inference_api/         FastAPI + scikit-learn, Redis-cached
  market_data_producer/  Simulates ticks into Kafka topic 'market.ticks'
  market_data_consumer/  Consumes ticks, calls API, emits signals
  fix_gateway/           Consumes signals, formats FIX 4.4 orders
k8s/                     Kubernetes manifests for EKS
terraform/               AWS infra: VPC, EKS, MSK, ElastiCache, ECR
tests/                   pytest suite
```

## Deploy

- **Kubernetes:** `kubectl apply -f k8s/`
- **AWS infra:** `cd terraform && terraform init && terraform apply`

See [terraform/README.md](terraform/README.md) for AWS cost warnings.

## Stack

Python 3.11 · FastAPI · scikit-learn · Apache Kafka (confluent-kafka) ·
Redis · simplefix (FIX 4.4) · Docker · Kubernetes · Terraform · AWS (EKS, MSK, ElastiCache, ECR)
