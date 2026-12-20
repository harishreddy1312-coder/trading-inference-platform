.PHONY: install train up down logs test clean

install:
	pip install -r requirements.txt

train:
	python services/inference_api/app/models/train.py

up:
	docker compose up --build -d

down:
	docker compose down -v

logs:
	docker compose logs -f --tail=100

test:
	pytest -q tests/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache
