# Personal Finance API - Microservices Architecture

A production-ready Personal Finance Management API built with microservices architecture, demonstrating enterprise-level software engineering practices.

## 🎯 Project Highlights

- **4 Microservices**: Auth, Transaction, Budget, and Analytics services
- **90%+ Test Coverage**: Comprehensive unit and integration tests
- **CI/CD Pipeline**: Automated testing, building, and deployment
- **System Design**: Redis caching, rate limiting, load balancing
- **Production-Ready**: Docker, Kubernetes, monitoring, and logging

## 📋 Table of Contents

- [Architecture](#architecture)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Deployment](#deployment)
- [Performance](#performance)
- [Contributing](#contributing)

## 🏗️ Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
┌──────▼──────────────────────────────────┐
│         Nginx Load Balancer             │
└──┬────────┬───────────┬─────────────┬───┘
   │        │           │             │
   │        │           │             │
┌──▼───┐ ┌──▼──────┐ ┌──▼──────┐ ┌───▼─────┐
│ Auth │ │Transaction│ │ Budget │ │Analytics│
│Service│ │ Service  │ │Service │ │ Service │
└──┬───┘ └──┬───────┘ └──┬─────┘ └───┬─────┘
   │        │            │            │
   └────────┴────────────┴────────────┘
            │            │
   ┌────────▼───┐   ┌────▼─────┐
   │ PostgreSQL │   │  Redis   │
   │  Database  │   │  Cache   │
   └────────────┘   └──────────┘
```

### Microservices

1. **Auth Service** (Port 8001)
   - User registration and authentication
   - JWT token generation and verification
   - Password hashing with bcrypt

2. **Transaction Service** (Port 8002)
   - CRUD operations for income/expenses
   - Transaction filtering and pagination
   - Redis caching for performance
   - Rate limiting (100 req/min per user)

3. **Budget Service** (Port 8003)
   - Budget creation and management
   - Spending alerts and notifications
   - Budget status tracking

4. **Analytics Service** (Port 8004)
   - Spending trends and patterns
   - Category-wise analysis
   - Financial insights and summaries

## ✨ Features

### Core Functionality
- ✅ User authentication with JWT
- ✅ Transaction management (income/expense tracking)
- ✅ Budget creation and monitoring
- ✅ Spending analytics and insights
- ✅ Category-based organization

### Technical Features
- ✅ RESTful API design
- ✅ PostgreSQL with connection pooling
- ✅ Redis caching (30% latency reduction)
- ✅ Rate limiting (100 requests/minute)
- ✅ Async request handling
- ✅ Comprehensive error handling
- ✅ API documentation (Swagger/OpenAPI)
- ✅ Health check endpoints

### Quality Assurance
- ✅ 90%+ test coverage
- ✅ Unit tests with pytest
- ✅ Integration tests
- ✅ Load testing (500+ concurrent users)
- ✅ Security scanning (bandit)
- ✅ Code linting (flake8, black)
- ✅ Type checking (mypy)

## 🛠️ Tech Stack

**Backend Framework:**
- FastAPI 0.104+
- Python 3.11+

**Databases:**
- PostgreSQL 15 (primary data store)
- Redis 7 (caching & rate limiting)

**Infrastructure:**
- Docker & Docker Compose
- Kubernetes
- Nginx (load balancer)

**Testing:**
- pytest
- pytest-cov
- pytest-asyncio
- httpx

**CI/CD:**
- GitHub Actions
- Docker Hub
- AWS ECS / GKE

## 🚀 Quick Start

### Prerequisites

```bash
# Required
- Docker Desktop 4.0+
- Docker Compose 2.0+
- Python 3.11+
- Git

# Optional (for Kubernetes)
- kubectl
- minikube or cloud provider
```

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/personal-finance-api.git
cd personal-finance-api
```

2. **Set up environment**
```bash
cp .env.example .env
# Edit .env with your configuration
nano .env
```

3. **Start services with Docker Compose**
```bash
# Build and start all services
docker-compose up -d

# Check service health
curl http://localhost:8001/health  # Auth Service
curl http://localhost:8002/health  # Transaction Service
curl http://localhost:8003/health  # Budget Service
curl http://localhost:8004/health  # Analytics Service
```

4. **Access the API**
- Auth Service: http://localhost:8001
- Transaction Service: http://localhost:8002
- Budget Service: http://localhost:8003
- Analytics Service: http://localhost:8004
- API Gateway: http://localhost (Nginx)
- API Docs: http://localhost:8001/docs

### Using Makefile

```bash
# View all available commands
make help

# Start all services
make up

# Run tests
make test

# View logs
make logs

# Stop services
make down
```

## 📚 API Documentation

### Authentication

**Register a new user:**
```bash
curl -X POST http://localhost:8001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "securepass123"
  }'
```

**Login:**
```bash
curl -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "password": "securepass123"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com"
  }
}
```

### Transactions

**Create a transaction:**
```bash
curl -X POST http://localhost:8002/api/transactions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "type": "expense",
    "amount": 50.99,
    "category": "food",
    "description": "Grocery shopping",
    "date": "2025-01-15"
  }'
```

**Get transactions:**
```bash
# All transactions
curl http://localhost:8002/api/transactions \
  -H "Authorization: Bearer YOUR_TOKEN"

# Filter by type
curl "http://localhost:8002/api/transactions?transaction_type=expense" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Filter by date range
curl "http://localhost:8002/api/transactions?start_date=2025-01-01&end_date=2025-01-31" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Get summary:**
```bash
curl http://localhost:8002/api/transactions/summary/all \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Budgets

**Create a budget:**
```bash
curl -X POST http://localhost:8003/api/budgets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "category": "food",
    "amount": 500.00,
    "period": "monthly",
    "start_date": "2025-01-01",
    "end_date": "2025-01-31",
    "alert_threshold": 80.0
  }'
```

**Check budget status:**
```bash
curl http://localhost:8003/api/budgets/1/status \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Analytics

**Get spending by category:**
```bash
curl http://localhost:8004/api/analytics/spending-by-category \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Get spending trends:**
```bash
curl "http://localhost:8004/api/analytics/trends?period=monthly&months=6" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

For complete API documentation, visit: http://localhost:8001/docs (Swagger UI)

## 🧪 Testing

### Run All Tests

```bash
# Using Docker Compose
docker-compose exec auth-service pytest tests/ -v
docker-compose exec transaction-service pytest tests/ -v
docker-compose exec budget-service pytest tests/ -v
docker-compose exec analytics-service pytest tests/ -v

# Or use Makefile
make test
```

### Run Tests with Coverage

```bash
# Generate coverage report
make test-coverage

# View HTML coverage report
# Open services/auth-service/htmlcov/index.html in browser
```

### Run Load Tests

```bash
# Make script executable
chmod +x scripts/load_test.sh

# Run load tests
./scripts/load_test.sh

# Custom configuration
BASE_URL=http://production.example.com ./scripts/load_test.sh
```

### Test Results

```
Auth Service:       95% coverage
Transaction Service: 92% coverage
Budget Service:      91% coverage
Analytics Service:   90% coverage

Overall:            92% coverage
```

## 🚢 Deployment

### Docker Compose (Development)

```bash
docker-compose up -d
```

### Kubernetes (Production)

```bash
# Create namespace and secrets
kubectl apply -f k8s/namespace.yaml
kubectl create secret generic postgres-secret \
  --from-literal=password=YOUR_PASSWORD \
  -n finance-api

# Deploy services
kubectl apply -f k8s/
# Or use Makefile
make deploy

# Check status
kubectl get pods -n finance-api
kubectl get services -n finance-api
```

### AWS ECS

1. Build and push Docker images:
```bash
docker build -t your-registry/auth-service:latest services/auth-service
docker push your-registry/auth-service:latest
```

2. Update task definitions in AWS ECS

3. Deploy via CI/CD or manually:
```bash
aws ecs update-service \
  --cluster finance-api-cluster \
  --service auth-service \
  --force-new-deployment
```

## 📊 Performance

### Load Test Results

- **Auth Service**: 150+ req/sec
- **Transaction Service (GET)**: 250+ req/sec
- **Transaction Service (POST)**: 80+ req/sec
- **Budget Service**: 200+ req/sec
- **Analytics Service**: 180+ req/sec

### Caching Performance

- Redis hit rate: 85%+
- Latency reduction: 30%
- Cache TTL: 5-10 minutes

### Database Performance

- Connection pooling: 10 connections
- Query optimization: Indexed columns
- Average query time: <50ms

## 🔐 Security

- JWT authentication with secure secret keys
- Password hashing with bcrypt
- SQL injection prevention (SQLAlchemy ORM)
- Rate limiting (100 req/min per user)
- Input validation with Pydantic
- Security scanning with bandit
- HTTPS in production (via ingress)

## 📈 Monitoring

### Health Checks

Each service exposes a `/health` endpoint:
```bash
curl http://localhost:8001/health
```

### Logging

Structured logging to stdout:
```bash
docker-compose logs -f service-name
```

### Metrics

- Prometheus metrics endpoint (optional)
- Grafana dashboards (optional)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guide
- Write tests for new features
- Maintain >90% code coverage
- Update documentation
- Run linters before committing

## 🙏 Acknowledgments

- FastAPI documentation and community
- PostgreSQL best practices
- Redis caching patterns
- Kubernetes deployment guides

---

**Built with ❤️ for learning and demonstration purposes**