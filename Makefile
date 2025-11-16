.PHONY: build up down logs test lint clean help

help:
	@echo "Available commands:"
	@echo "  make build   - Build all Docker images"
	@echo "  make up      - Start all services"
	@echo "  make down    - Stop all services"
	@echo "  make logs    - Tail logs from all services"
	@echo "  make test    - Run unit tests"
	@echo "  make lint    - Run code linters"
	@echo "  make clean   - Remove containers and volumes"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

test:
	pytest -v --tb=short

lint:
	flake8 services/ scripts/ --max-line-length=120 --exclude=__pycache__,venv
	black --check services/ scripts/

format:
	black services/ scripts/

clean:
	docker-compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

