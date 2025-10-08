#!/bin/bash
# scripts/monitoring_setup.sh
# Set up monitoring with Prometheus and Grafana

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== Setting up Monitoring ===${NC}\n"

# Add Helm repos
echo -e "${YELLOW}>>> Adding Helm repositories...${NC}"
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
echo "✓ Helm repos added"

# Create monitoring namespace
echo -e "${YELLOW}>>> Creating monitoring namespace...${NC}"
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
echo "✓ Namespace created"

# Install Prometheus
echo -e "${YELLOW}>>> Installing Prometheus...${NC}"
helm install prometheus prometheus-community/kube-prometheus-stack \
    -n monitoring \
    --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false

echo "✓ Prometheus installed"

# Wait for pods to be ready
echo -e "${YELLOW}>>> Waiting for monitoring pods...${NC}"
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=prometheus -n monitoring --timeout=300s
echo "✓ Monitoring stack ready"

# Get Grafana password
GRAFANA_PASSWORD=$(kubectl get secret -n monitoring prometheus-grafana -o jsonpath="{.data.admin-password}" | base64 --decode)

echo -e "\n${GREEN}=== Monitoring Setup Complete ===${NC}"
echo ""
echo "Access Grafana:"
echo "  kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80"
echo "  URL: http://localhost:3000"
echo "  Username: admin"
echo "  Password: $GRAFANA_PASSWORD"
echo ""
echo "Access Prometheus:"
echo "  kubectl port-forward -n monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090"
echo "  URL: http://localhost:9090"