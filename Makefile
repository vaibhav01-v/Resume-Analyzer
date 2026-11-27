.PHONY: help install test test-unit test-integration lint format run-api run-ui docker-up docker-down clean

PYTHON ?= python
VENV_BIN ?= .venv/bin

help:
	@echo "Available commands:"
	@echo "  make install           Create virtualenv and install dependencies"
	@echo "  make test              Run full test suite with coverage report"
	@echo "  make test-unit         Run unit test suite"
	@echo "  make test-integration  Run integration test suite"
	@echo "  make lint              Check code style with ruff"
	@echo "  make format            Reformat code with ruff format"
	@echo "  make run-api           Launch FastAPI backend (uvicorn)"
	@echo "  make run-ui            Launch Streamlit frontend"
	@echo "  make docker-up         Build and launch both services via Docker Compose"
	@echo "  make docker-down       Stop running Docker Compose services"
	@echo "  make clean             Remove bytecode and cache artifacts"

install:
	$(PYTHON) -m venv .venv
	$(VENV_BIN)/pip install --upgrade pip
	$(VENV_BIN)/pip install -r requirements.txt
	$(VENV_BIN)/pip install -e .
	$(VENV_BIN)/python -m spacy download en_core_web_sm

test:
	$(VENV_BIN)/pytest --cov=src --cov=api --cov=frontend --cov-report=term-missing

test-unit:
	$(VENV_BIN)/pytest -m unit -v

test-integration:
	$(VENV_BIN)/pytest -m integration -v

lint:
	$(VENV_BIN)/ruff check .

format:
	$(VENV_BIN)/ruff format .

run-api:
	$(VENV_BIN)/uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload

run-ui:
	$(VENV_BIN)/streamlit run frontend/app.py --server.port 8501

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .coverage htmlcov dist build *.egg-info
