#!/bin/bash

# ============================================
#   Validate API Deployment
# ============================================

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "============================================"
echo "  Validate API Deployment"
echo "============================================"
echo ""

# Load API URL
if [ ! -f "API_URL.txt" ]; then
    echo -e "${RED}❌ Erro: API_URL.txt não encontrado${NC}"
    exit 1
fi

# Extract only variable definitions (first 2 lines)
eval "$(head -n 2 API_URL.txt)"

if [ -z "$API_ENDPOINT" ]; then
    echo -e "${RED}❌ Erro: API_ENDPOINT não definido em API_URL.txt${NC}"
    exit 1
fi

echo -e "${BLUE}API Endpoint: ${API_ENDPOINT}${NC}"
echo ""

VALIDATION_FAILED=false

# ============ Test 1: Health Check ============
echo -e "${BLUE}🔍 Test 1: Health Check${NC}"
echo "========================"

RESPONSE=$(curl -s -w "\n%{http_code}" "${API_ENDPOINT}/health")
BODY=$(echo "$RESPONSE" | head -n -1)
STATUS_CODE=$(echo "$RESPONSE" | tail -n 1)

if [ "$STATUS_CODE" != "200" ]; then
    echo -e "${RED}❌ FALHOU: Status code ${STATUS_CODE} (esperado 200)${NC}"
    echo "Response: ${BODY}"
    VALIDATION_FAILED=true
else
    # Validate response contains "status"
    if echo "$BODY" | grep -q '"status"'; then
        echo -e "${GREEN}✓ Passou: Status 200, response válido${NC}"
        echo "Response: ${BODY}"
    else
        echo -e "${RED}❌ FALHOU: Response inválido (sem campo 'status')${NC}"
        echo "Response: ${BODY}"
        VALIDATION_FAILED=true
    fi
fi

echo ""

# ============ Test 2: Services Endpoint ============
echo -e "${BLUE}🔍 Test 2: Services Endpoint${NC}"
echo "=============================="

RESPONSE=$(curl -s -w "\n%{http_code}" "${API_ENDPOINT}/services")
BODY=$(echo "$RESPONSE" | head -n -1)
STATUS_CODE=$(echo "$RESPONSE" | tail -n 1)

if [ "$STATUS_CODE" != "200" ]; then
    echo -e "${RED}❌ FALHOU: Status code ${STATUS_CODE} (esperado 200)${NC}"
    echo "Response: ${BODY}"
    VALIDATION_FAILED=true
else
    # Validate response is array
    if echo "$BODY" | grep -q '\['; then
        echo -e "${GREEN}✓ Passou: Status 200, response é array${NC}"
        
        # Show number of services
        SERVICE_COUNT=$(echo "$BODY" | grep -o '"service_name"' | wc -l)
        echo "Serviços encontrados: ${SERVICE_COUNT}"
        
        # Show first service if exists
        if [ "$SERVICE_COUNT" -gt 0 ]; then
            echo "Exemplo: $(echo "$BODY" | head -c 200)..."
        fi
    else
        echo -e "${RED}❌ FALHOU: Response não é array${NC}"
        echo "Response: ${BODY}"
        VALIDATION_FAILED=true
    fi
fi

echo ""

# ============ Final Result ============
if [ "$VALIDATION_FAILED" = true ]; then
    echo -e "${RED}============================================${NC}"
    echo -e "${RED}  ❌ Validação FALHOU!${NC}"
    echo -e "${RED}============================================${NC}"
    exit 1
else
    echo -e "${GREEN}============================================${NC}"
    echo -e "${GREEN}  ✅ Validação Passou!${NC}"
    echo -e "${GREEN}============================================${NC}"
    exit 0
fi
