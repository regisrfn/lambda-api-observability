#!/bin/bash

# ============================================
#   Run Tests - Observability Backend
# ============================================

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

TEST_TYPE=${1:-"all"}  # all, unit, integration

echo "============================================"
echo "  Run Tests - Lambda API Observability"
echo "============================================"
echo ""

cd lambda

# ============ Setup Test Environment ============
echo -e "${BLUE}🔧 Setup Test Environment${NC}"
echo "=============================="

# Install dev dependencies
if [ ! -d ".venv" ]; then
    echo "Criando virtual environment..."
    python3 -m venv .venv
fi

echo "Ativando virtual environment..."
source .venv/bin/activate

echo "Instalando dependências..."
pip install -q -r requirements.txt
pip install -q -r requirements-dev.txt

echo -e "${GREEN}✓ Ambiente configurado${NC}"
echo ""

# ============ Run Tests ============

if [ "$TEST_TYPE" == "unit" ] || [ "$TEST_TYPE" == "all" ]; then
    echo -e "${BLUE}🧪 Executando Testes Unitários${NC}"
    echo "=============================="
    
    pytest tests/ -v --cov=. --cov-report=term-missing --cov-report=html \
        -m "not integration"
    
    echo ""
fi

if [ "$TEST_TYPE" == "integration" ] || [ "$TEST_TYPE" == "all" ]; then
    echo -e "${BLUE}🔗 Executando Testes de Integração${NC}"
    echo "=============================="
    
    # Load environment variables for integration tests
    if [ -f "../terraform/API_URL.txt" ]; then
        source ../terraform/API_URL.txt
        export API_ENDPOINT
        echo "API Endpoint configurado: ${API_ENDPOINT}"
    else
        echo -e "${YELLOW}⚠️  API_URL.txt não encontrado, pulando testes de integração${NC}"
        echo "Execute o deploy primeiro: scripts/deploy-main.sh"
        deactivate
        cd ..
        exit 0
    fi
    
    pytest tests/integration/ -v -m "integration"
    
    echo ""
fi

# ============ Coverage Report ============
if [ "$TEST_TYPE" == "all" ]; then
    echo -e "${BLUE}📊 Coverage Report${NC}"
    echo "==================="
    
    if [ -d "htmlcov" ]; then
        COVERAGE=$(grep -oP 'pc_cov">\d+%' htmlcov/index.html | head -1 | grep -oP '\d+' || echo "N/A")
        echo -e "Total Coverage: ${GREEN}${COVERAGE}%${NC}"
        echo "HTML Report: lambda/htmlcov/index.html"
    fi
    
    echo ""
fi

deactivate

# ============================================
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  ✅ Testes Concluídos!${NC}"
echo -e "${GREEN}============================================${NC}"

cd ..
