---
# Makefile
.PHONY: help setup build up down restart logs test test-coverage lint format clean deploy

help:
	@echo "Personal Finance API - Available Commands:"
	@echo "  make setup          - Initial project setup"
	@echo "  make build          - Build all Docker images"
	@echo "  make up             - Start all services"
	@echo "  make down           - Stop all services"
	@echo "  make restart        - Restart all services"
	@echo "  make logs           - View logs from all services"
	@echo "  make test           - Run all tests"
	@echo "  make test-coverage  - Run tests with coverage report"
	@echo "  make lint           - Run linting checks"
	@echo "  make format         - Format code"
	@echo "  make clean          - Clean up containers and volumes"
	@echo "  make deploy         - Deploy to Kubernetes"

setup:
	@echo "Setting up the project..."
	cp .env.example .env
	@echo "Please edit .env file with your configuration"

build:
	@echo "Building Docker images..."
	docker-compose build

up:
	@echo "Starting services..."
	docker-compose up -d
	@echo "Services started. Access points:"
	@echo "  - Auth Service: http://localhost:8001"
	@echo "  - Transaction Service: http://localhost:8002"
	@echo "  - Budget Service: http://localhost:8003"
	@echo "  - Analytics Service: http://localhost:8004"
	@echo "  - API Gateway (Nginx): http://localhost:80"

down:
	@echo "Stopping services..."
	docker-compose down

restart:
	@echo "Restarting services..."
	docker-compose restart

logs:
	docker-compose logs -f

test:
	@echo "Running tests for all services..."
	docker-compose exec auth-service pytest tests/ -v
	docker-compose exec transaction-service pytest tests/ -v
	docker-compose exec budget-service pytest tests/ -v
	docker-compose exec analytics-service pytest tests/ -v

test-coverage:
	@echo "Running tests with coverage..."
	docker-compose exec auth-service pytest tests/ --cov=app --cov-report=html --cov-report=term
	docker-compose exec transaction-service pytest tests/ --cov=app --cov-report=html --cov-report=term
	docker-compose exec budget-service pytest tests/ --cov=app --cov-report=html --cov-report=term

lint:
	@echo "Running linting checks..."
	docker-compose exec auth-service flake8 app
	docker-compose exec transaction-service flake8 app
	docker-compose exec budget-service flake8 app
	docker-compose exec analytics-service flake8 app

format:
	@echo "Formatting code..."
	docker-compose exec auth-service black app
	docker-compose exec transaction-service black app
	docker-compose exec budget-service black app
	docker-compose exec analytics-service black app

clean:
	@echo "Cleaning up..."
	docker-compose down -v
	docker system prune -f

deploy:
	@echo "Deploying to Kubernetes..."
	kubectl apply -f k8s/namespace.yaml
	kubectl apply -f k8s/postgres-deployment.yaml
	kubectl apply -f k8s/redis-deployment.yaml
	kubectl apply -f k8s/auth-service.yaml
	kubectl apply -f k8s/transaction-service.yaml
	kubectl apply -f k8s/budget-service.yaml
	kubectl apply -f k8s/analytics-service.yaml
	kubectl apply -f k8s/ingress.yaml

load-test:
	@echo "Running load tests..."
	./scripts/load_test.sh
