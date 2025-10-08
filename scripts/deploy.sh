#!/bin/bash
# scripts/deploy.sh
# Deployment script for Personal Finance API

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== Personal Finance API Deployment ===${NC}\n"

# Configuration
ENVIRONMENT=${1:-staging}
REGISTRY=${DOCKER_REGISTRY:-"your-docker-username"}
TAG=${DOCKER_TAG:-"latest"}

echo "Environment: $ENVIRONMENT"
echo "Docker Registry: $REGISTRY"
echo "Tag: $TAG"
echo ""

# Build Docker images
echo -e "${YELLOW}>>> Building Docker images...${NC}"
docker-compose build

# Tag images
echo -e "${YELLOW}>>> Tagging images...${NC}"
for service in auth-service transaction-service budget-service analytics-service; do
    docker tag ${service}:latest ${REGISTRY}/${service}:${TAG}
    docker tag ${service}:latest ${REGISTRY}/${service}:${ENVIRONMENT}
    echo "✓ Tagged ${service}"
done

# Push images
echo -e "${YELLOW}>>> Pushing images to registry...${NC}"
for service in auth-service transaction-service budget-service analytics-service; do
    docker push ${REGISTRY}/${service}:${TAG}
    docker push ${REGISTRY}/${service}:${ENVIRONMENT}
    echo "✓ Pushed ${service}"
done

# Deploy to Kubernetes
if [ "$ENVIRONMENT" = "production" ] || [ "$ENVIRONMENT" = "staging" ]; then
    echo -e "${YELLOW}>>> Deploying to Kubernetes ($ENVIRONMENT)...${NC}"
    
    # Update image tags in deployments
    kubectl set image deployment/auth-service \
        auth-service=${REGISTRY}/auth-service:${TAG} \
        -n finance-api
    
    kubectl set image deployment/transaction-service \
        transaction-service=${REGISTRY}/transaction-service:${TAG} \
        -n finance-api
    
    kubectl set image deployment/budget-service \
        budget-service=${REGISTRY}/budget-service:${TAG} \
        -n finance-api
    
    kubectl set image deployment/analytics-service \
        analytics-service=${REGISTRY}/analytics-service:${TAG} \
        -n finance-api
    
    echo "✓ Updated deployments"
    
    # Wait for rollout
    echo -e "${YELLOW}>>> Waiting for rollout to complete...${NC}"
    kubectl rollout status deployment/auth-service -n finance-api
    kubectl rollout status deployment/transaction-service -n finance-api
    kubectl rollout status deployment/budget-service -n finance-api
    kubectl rollout status deployment/analytics-service -n finance-api
    
    echo -e "${GREEN}✓ Deployment completed successfully!${NC}"
fi

# Verify deployment
echo -e "${YELLOW}>>> Verifying deployment...${NC}"
if [ "$ENVIRONMENT" = "production" ] || [ "$ENVIRONMENT" = "staging" ]; then
    kubectl get pods -n finance-api
    kubectl get services -n finance-api
else
    docker-compose ps
fi

echo -e "\n${GREEN}=== Deployment Complete ===${NC}"