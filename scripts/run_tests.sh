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

# ============ Setup Test Environment ============
echo -e "${BLUE}🔧 Setup Test Environment${NC}"
echo "=============================="

# Use existing .venv from project root
if [ -f ".venv/bin/activate" ]; then
    echo "Usando .venv do projeto..."
    source .venv/bin/activate
elif [ -f "venv/bin/activate" ]; then
    echo "Usando venv do projeto..."
    source venv/bin/activate
else
    echo -e "${RED}❌ Erro: .venv não encontrado${NC}"
    echo "Crie o ambiente virtual primeiro:"
    echo "  python3 -m venv .venv"
    echo "  source .venv/bin/activate"
    echo "  pip install -r lambda/requirements-dev.txt"
    exit 1
fi

# Verify pytest is installed
if ! command -v pytest &> /dev/null; then
    echo -e "${RED}❌ Erro: pytest não instalado no .venv${NC}"
    echo "Instale as dependências: pip install -r lambda/requirements-dev.txt"
    exit 1
fi

echo -e "${GREEN}✓ Ambiente configurado${NC}"
echo ""

cd lambda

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
    if [ -f "../API_URL.txt" ]; then
        # Extract API_ENDPOINT from the file
        export OBSERVABILITY_API_URL=$(grep "^API_ENDPOINT=" ../API_URL.txt | cut -d'=' -f2)
        if [ -z "$OBSERVABILITY_API_URL" ]; then
            echo -e "${RED}❌ Erro: API_ENDPOINT não encontrado em API_URL.txt${NC}"
            deactivate
            cd ..
            exit 1
        fi
        echo "API Endpoint configurado: ${OBSERVABILITY_API_URL}"
    else
        echo -e "${YELLOW}⚠️  API_URL.txt não encontrado, pulando testes de integração${NC}"
        echo "Execute o deploy primeiro: bash scripts/deploy-main.sh"
        deactivate
        cd ..
        exit 0
    fi
    
    pytest tests/integration/ -v -m "integration and not slow"
    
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
