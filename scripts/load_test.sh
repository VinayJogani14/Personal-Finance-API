#!/bin/bash

# Load Testing Script for Personal Finance API
# Requirements: apache2-utils (ab), jq

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
BASE_URL="${BASE_URL:-http://localhost}"
AUTH_SERVICE="${BASE_URL}:8001"
TRANSACTION_SERVICE="${BASE_URL}:8002"
BUDGET_SERVICE="${BASE_URL}:8003"
ANALYTICS_SERVICE="${BASE_URL}:8004"

# Test parameters
REQUESTS=1000
CONCURRENCY=50
TEST_USER="loadtest@example.com"
TEST_PASS="loadtest123"

echo -e "${GREEN}=== Personal Finance API Load Testing ===${NC}\n"

# Function to print section headers
print_section() {
    echo -e "\n${YELLOW}>>> $1${NC}"
}

# Function to check if service is up
check_service() {
    local service=$1
    local url=$2
    echo -n "Checking $service... "
    if curl -s -f "$url/health" > /dev/null; then
        echo -e "${GREEN}OK${NC}"
        return 0
    else
        echo -e "${RED}FAILED${NC}"
        return 1
    fi
}

# Check all services
print_section "Checking Services"
check_service "Auth Service" "$AUTH_SERVICE" || exit 1
check_service "Transaction Service" "$TRANSACTION_SERVICE" || exit 1
check_service "Budget Service" "$BUDGET_SERVICE" || exit 1
check_service "Analytics Service" "$ANALYTICS_SERVICE" || exit 1

# Setup: Create test user
print_section "Setting Up Test User"
REGISTER_RESPONSE=$(curl -s -X POST "$AUTH_SERVICE/api/auth/register" \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"loadtester\",\"email\":\"$TEST_USER\",\"password\":\"$TEST_PASS\"}" 2>&1)

if echo "$REGISTER_RESPONSE" | grep -q "already registered"; then
    echo "Test user already exists, continuing..."
else
    echo "Test user created successfully"
fi

# Get authentication token
print_section "Getting Authentication Token"
TOKEN=$(curl -s -X POST "$AUTH_SERVICE/api/auth/login" \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$TEST_USER\",\"password\":\"$TEST_PASS\"}" \
    | jq -r '.access_token')

if [ -z "$TOKEN" ] || [ "$TOKEN" = "null" ]; then
    echo -e "${RED}Failed to get authentication token${NC}"
    exit 1
fi
echo -e "${GREEN}Token obtained successfully${NC}"

# Create test data files
print_section "Creating Test Data Files"

# Login request
cat > /tmp/login.json << EOF
{"username":"$TEST_USER","password":"$TEST_PASS"}
EOF

# Transaction request
cat > /tmp/transaction.json << EOF
{"type":"expense","amount":50.0,"category":"food","description":"Test","date":"2025-01-15"}
EOF

# Budget request
cat > /tmp/budget.json << EOF
{"category":"food","amount":500.0,"period":"monthly","start_date":"2025-01-01","end_date":"2025-01-31"}
EOF

# Test 1: Auth Service Load Test
print_section "Test 1: Auth Service - Login Endpoint"
echo "Running $REQUESTS requests with $CONCURRENCY concurrent connections..."
ab -n $REQUESTS -c $CONCURRENCY \
    -p /tmp/login.json \
    -T application/json \
    -g /tmp/auth_results.tsv \
    "$AUTH_SERVICE/api/auth/login" 2>&1 | tee /tmp/auth_load_test.log

# Extract key metrics
echo -e "\n${GREEN}Key Metrics:${NC}"
grep "Requests per second" /tmp/auth_load_test.log
grep "Time per request" /tmp/auth_load_test.log | head -1
grep "Failed requests" /tmp/auth_load_test.log

# Test 2: Transaction Service Load Test
print_section "Test 2: Transaction Service - GET Transactions"
echo "Running $REQUESTS requests with $CONCURRENCY concurrent connections..."
ab -n $REQUESTS -c $CONCURRENCY \
    -H "Authorization: Bearer $TOKEN" \
    -g /tmp/transaction_get_results.tsv \
    "$TRANSACTION_SERVICE/api/transactions" 2>&1 | tee /tmp/transaction_get_load_test.log

echo -e "\n${GREEN}Key Metrics:${NC}"
grep "Requests per second" /tmp/transaction_get_load_test.log
grep "Time per request" /tmp/transaction_get_load_test.log | head -1
grep "Failed requests" /tmp/transaction_get_load_test.log

# Test 3: Transaction Service - POST (Create)
print_section "Test 3: Transaction Service - POST Transactions"
REDUCED_REQUESTS=500  # Reduce for POST requests
echo "Running $REDUCED_REQUESTS requests with $CONCURRENCY concurrent connections..."
ab -n $REDUCED_REQUESTS -c $CONCURRENCY \
    -p /tmp/transaction.json \
    -T application/json \
    -H "Authorization: Bearer $TOKEN" \
    -g /tmp/transaction_post_results.tsv \
    "$TRANSACTION_SERVICE/api/transactions" 2>&1 | tee /tmp/transaction_post_load_test.log

echo -e "\n${GREEN}Key Metrics:${NC}"
grep "Requests per second" /tmp/transaction_post_load_test.log
grep "Time per request" /tmp/transaction_post_load_test.log | head -1
grep "Failed requests" /tmp/transaction_post_load_test.log

# Test 4: Budget Service Load Test
print_section "Test 4: Budget Service - GET Budgets"
echo "Running $REQUESTS requests with $CONCURRENCY concurrent connections..."
ab -n $REQUESTS -c $CONCURRENCY \
    -H "Authorization: Bearer $TOKEN" \
    -g /tmp/budget_results.tsv \
    "$BUDGET_SERVICE/api/budgets" 2>&1 | tee /tmp/budget_load_test.log

echo -e "\n${GREEN}Key Metrics:${NC}"
grep "Requests per second" /tmp/budget_load_test.log
grep "Time per request" /tmp/budget_load_test.log | head -1
grep "Failed requests" /tmp/budget_load_test.log

# Test 5: Analytics Service Load Test
print_section "Test 5: Analytics Service - Summary"
echo "Running $REQUESTS requests with $CONCURRENCY concurrent connections..."
ab -n $REQUESTS -c $CONCURRENCY \
    -H "Authorization: Bearer $TOKEN" \
    -g /tmp/analytics_results.tsv \
    "$ANALYTICS_SERVICE/api/analytics/summary" 2>&1 | tee /tmp/analytics_load_test.log

echo -e "\n${GREEN}Key Metrics:${NC}"
grep "Requests per second" /tmp/analytics_load_test.log
grep "Time per request" /tmp/analytics_load_test.log | head -1
grep "Failed requests" /tmp/analytics_load_test.log

# Test 6: Rate Limiting Test
print_section "Test 6: Rate Limiting Test"
echo "Testing rate limiter with 200 requests..."
ab -n 200 -c 1 \
    -H "Authorization: Bearer $TOKEN" \
    "$TRANSACTION_SERVICE/api/transactions" 2>&1 | tee /tmp/rate_limit_test.log

# Check for 429 responses
RATE_LIMIT_HITS=$(grep "Non-2xx responses" /tmp/rate_limit_test.log | awk '{print $3}')
if [ ! -z "$RATE_LIMIT_HITS" ] && [ "$RATE_LIMIT_HITS" -gt 0 ]; then
    echo -e "${GREEN}Rate limiting is working! $RATE_LIMIT_HITS requests were rate limited${NC}"
else
    echo -e "${YELLOW}No rate limiting detected (may need adjustment)${NC}"
fi

# Generate Summary Report
print_section "Load Test Summary"
cat > /tmp/load_test_summary.txt << EOF
===========================================
Personal Finance API - Load Test Summary
===========================================
Date: $(date)
Configuration:
  - Requests: $REQUESTS
  - Concurrency: $CONCURRENCY
  - Base URL: $BASE_URL

Results:
--------
Auth Service (Login):
$(grep "Requests per second" /tmp/auth_load_test.log)
$(grep "Time per request" /tmp/auth_load_test.log | head -1)

Transaction Service (GET):
$(grep "Requests per second" /tmp/transaction_get_load_test.log)
$(grep "Time per request" /tmp/transaction_get_load_test.log | head -1)

Transaction Service (POST):
$(grep "Requests per second" /tmp/transaction_post_load_test.log)
$(grep "Time per request" /tmp/transaction_post_load_test.log | head -1)

Budget Service (GET):
$(grep "Requests per second" /tmp/budget_load_test.log)
$(grep "Time per request" /tmp/budget_load_test.log | head -1)

Analytics Service (Summary):
$(grep "Requests per second" /tmp/analytics_load_test.log)
$(grep "Time per request" /tmp/analytics_load_test.log | head -1)

===========================================
EOF

cat /tmp/load_test_summary.txt

# Performance Targets Check
print_section "Performance Target Check"
check_performance() {
    local service=$1
    local rps=$2
    local target=$3
    
    if (( $(echo "$rps >= $target" | bc -l) )); then
        echo -e "$service: ${GREEN}PASS${NC} ($rps req/sec >= $target req/sec target)"
    else
        echo -e "$service: ${RED}FAIL${NC} ($rps req/sec < $target req/sec target)"
    fi
}

AUTH_RPS=$(grep "Requests per second" /tmp/auth_load_test.log | awk '{print $4}')
TRANS_GET_RPS=$(grep "Requests per second" /tmp/transaction_get_load_test.log | awk '{print $4}')
TRANS_POST_RPS=$(grep "Requests per second" /tmp/transaction_post_load_test.log | awk '{print $4}')

check_performance "Auth Service" "$AUTH_RPS" "100"
check_performance "Transaction GET" "$TRANS_GET_RPS" "200"
check_performance "Transaction POST" "$TRANS_POST_RPS" "50"

# Cleanup
print_section "Cleaning Up"
rm -f /tmp/login.json /tmp/transaction.json /tmp/budget.json
echo "Temporary files cleaned up"

echo -e "\n${GREEN}=== Load Testing Complete ===${NC}"
echo "Full results available in /tmp/*_load_test.log"
echo "Summary saved to /tmp/load_test_summary.txt"