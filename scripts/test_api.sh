#!/bin/bash

# ============================================
#   Test API Endpoints
# ============================================

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

# Load API URL
if [ -f "terraform/API_URL.txt" ]; then
    source terraform/API_URL.txt
else
    echo -e "${RED}❌ Erro: terraform/API_URL.txt não encontrado${NC}"
    echo "Execute scripts/deploy-main.sh primeiro"
    exit 1
fi

echo "============================================"
echo "  Test API Endpoints"
echo "============================================"
echo ""
echo "API Endpoint: ${API_ENDPOINT}"
echo ""

# ============ Test Health ============
echo -e "${BLUE}🔍 Test 1: Health Check${NC}"
echo "========================"

RESPONSE=$(curl -s -w "\n%{http_code}" "${API_ENDPOINT}/health")
BODY=$(echo "$RESPONSE" | head -n -1)
STATUS=$(echo "$RESPONSE" | tail -n 1)

echo "Response: ${BODY}"
if [ "$STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Health check OK (${STATUS})${NC}"
else
    echo -e "${RED}✗ Health check failed (${STATUS})${NC}"
fi
echo ""

# ============ Test Ingest Log ============
echo -e "${BLUE}📝 Test 2: Ingest Log${NC}"
echo "======================"

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")

RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "${API_ENDPOINT}/logs" \
    -H "Content-Type: application/json" \
    -d "{
        \"service_name\": \"test-service\",
        \"trace_id\": \"test-$(date +%s)\",
        \"level\": \"INFO\",
        \"message\": \"Test log entry from deployment script\",
        \"duration_ms\": 125,
        \"status\": \"success\",
        \"endpoint\": \"/api/test\",
        \"metadata\": {\"test\": true}
    }")

BODY=$(echo "$RESPONSE" | head -n -1)
STATUS=$(echo "$RESPONSE" | tail -n 1)

echo "Response: ${BODY}"
if [ "$STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Log ingested OK (${STATUS})${NC}"
else
    echo -e "${RED}✗ Log ingest failed (${STATUS})${NC}"
fi
echo ""

# Wait for DynamoDB consistency
sleep 2

# ============ Test Query Logs ============
echo -e "${BLUE}🔎 Test 3: Query Logs${NC}"
echo "======================"

START_TIME=$(date -u -d "1 hour ago" +"%Y-%m-%dT%H:%M:%SZ")
END_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

RESPONSE=$(curl -s -w "\n%{http_code}" "${API_ENDPOINT}/logs/query?service_name=test-service&start_time=${START_TIME}&end_time=${END_TIME}&limit=10")

BODY=$(echo "$RESPONSE" | head -n -1)
STATUS=$(echo "$RESPONSE" | tail -n 1)

echo "Response: ${BODY}"
if [ "$STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Query logs OK (${STATUS})${NC}"
else
    echo -e "${RED}✗ Query logs failed (${STATUS})${NC}"
fi
echo ""

# ============ Test Metrics ============
echo -e "${BLUE}📊 Test 4: Get Metrics${NC}"
echo "======================="

RESPONSE=$(curl -s -w "\n%{http_code}" "${API_ENDPOINT}/metrics?service_name=test-service&start_time=${START_TIME}&end_time=${END_TIME}&metric_type=count&period=5m")

BODY=$(echo "$RESPONSE" | head -n -1)
STATUS=$(echo "$RESPONSE" | tail -n 1)

echo "Response: ${BODY}"
if [ "$STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Get metrics OK (${STATUS})${NC}"
else
    echo -e "${RED}✗ Get metrics failed (${STATUS})${NC}"
fi
echo ""

# ============ Test Patterns ============
echo -e "${BLUE}🔍 Test 5: Detect Patterns${NC}"
echo "==========================="

RESPONSE=$(curl -s -w "\n%{http_code}" "${API_ENDPOINT}/patterns?service_name=test-service&lookback_minutes=30")

BODY=$(echo "$RESPONSE" | head -n -1)
STATUS=$(echo "$RESPONSE" | tail -n 1)

echo "Response: ${BODY}"
if [ "$STATUS" == "200" ]; then
    echo -e "${GREEN}✓ Detect patterns OK (${STATUS})${NC}"
else
    echo -e "${RED}✗ Detect patterns failed (${STATUS})${NC}"
fi
echo ""

# ============================================
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  ✅ API Tests Completed!${NC}"
echo -e "${GREEN}============================================${NC}"
