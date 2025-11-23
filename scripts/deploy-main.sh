#!/bin/bash

# ============================================
#   Deploy Lambda API Observability
# ============================================

set -e  # Exit on error

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo "============================================"
echo "  Deploy Lambda API Observability"
echo "============================================"
echo ""

# ============ FASE 0: Testes Unitários ============
echo -e "${BLUE}🧪 FASE 0: Testes Unitários (Pré-Build)${NC}"
echo "=========================================="

if bash scripts/run_tests.sh unit; then
    echo -e "${GREEN}✅ Todos os testes unitários passaram!${NC}"
else
    echo -e "${RED}❌ Testes unitários falharam! Deploy cancelado.${NC}"
    exit 1
fi

# ============ FASE 1: Validações ============
echo ""
echo -e "${BLUE}🔍 FASE 1: Validações${NC}"
echo "========================"

if [ ! -f "lambda/requirements.txt" ]; then
    echo -e "${RED}❌ Erro: lambda/requirements.txt não encontrado${NC}"
    exit 1
fi
echo "✓ requirements.txt encontrado"

if [ ! -f "terraform/terraform.tfvars" ]; then
    echo -e "${RED}❌ Erro: terraform/terraform.tfvars não encontrado${NC}"
    exit 1
fi
echo "✓ terraform.tfvars encontrado"

# ============ FASE 2: Build Lambda Package ============
echo ""
echo -e "${BLUE}🔧 FASE 2: Build Lambda API Package${NC}"
echo "======================================"

# Create build directory
rm -rf terraform/build
mkdir -p terraform/build/lambda_package

# Copy Lambda code
echo "Copiando código Lambda API..."
cp -r lambda/* terraform/build/lambda_package/

# Install dependencies
echo "Instalando dependências..."

# Use pip from .venv if it exists
if [ -f ".venv/bin/pip" ]; then
    echo "Usando pip do .venv"
    .venv/bin/pip install -r lambda/requirements.txt -t terraform/build/lambda_package/ --quiet
elif [ -f "venv/bin/pip" ]; then
    echo "Usando pip do venv"
    venv/bin/pip install -r lambda/requirements.txt -t terraform/build/lambda_package/ --quiet
else
    echo "⚠️  Aviso: .venv não encontrado, usando pip padrão"
    pip install -r lambda/requirements.txt -t terraform/build/lambda_package/ --quiet
fi

# Remove unnecessary files
echo "Removendo arquivos desnecessários..."
cd terraform/build/lambda_package
rm -rf tests/ __pycache__/ */__pycache__/ requirements-dev.txt venv/ .pytest_cache/ .coverage htmlcov/
find . -type d -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Create ZIP
echo "Criando pacote ZIP..."
zip -r ../lambda-api.zip . -q

cd ../../..

ZIP_SIZE=$(du -h terraform/build/lambda-api.zip | cut -f1)
echo -e "${GREEN}✓ Lambda API package criado (${ZIP_SIZE})${NC}"

# ============ FASE 3: Terraform Init ============
echo ""
echo -e "${BLUE}🔧 FASE 3: Terraform Init${NC}"
echo "=============================="

cd terraform
terraform init
echo -e "${GREEN}✓ Terraform inicializado${NC}"

# ============ FASE 4: Terraform Validate ============
echo ""
echo -e "${BLUE}✅ FASE 4: Terraform Validate${NC}"
echo "=================================="

terraform validate
echo -e "${GREEN}✓ Configuração validada${NC}"

# ============ FASE 5: Terraform Plan ============
echo ""
echo -e "${BLUE}📋 FASE 5: Terraform Plan${NC}"
echo "============================="

terraform plan -out=tfplan
echo -e "${GREEN}✓ Plano criado (tfplan)${NC}"

# ============ FASE 6: Terraform Apply ============
echo ""
echo -e "${BLUE}🚀 FASE 6: Terraform Apply${NC}"
echo "=============================="

terraform apply tfplan
echo -e "${GREEN}✓ Infraestrutura criada${NC}"

# ============ FASE 7: Outputs ============
echo ""
echo -e "${BLUE}📤 FASE 7: Outputs${NC}"
echo "==================="

API_ENDPOINT=$(terraform output -raw api_endpoint)
LAMBDA_NAME=$(terraform output -raw lambda_api_function_name)

echo ""
echo "API Endpoint:   ${API_ENDPOINT}"
echo "Lambda Name:    ${LAMBDA_NAME}"
echo ""

# Save outputs
cat > ../API_URL.txt << EOF
API_ENDPOINT=${API_ENDPOINT}
LAMBDA_NAME=${LAMBDA_NAME}

Endpoints disponíveis:
  GET  ${API_ENDPOINT}/health
  POST ${API_ENDPOINT}/logs
  GET  ${API_ENDPOINT}/logs/query
  GET  ${API_ENDPOINT}/metrics
  GET  ${API_ENDPOINT}/patterns
  GET  ${API_ENDPOINT}/patterns/history
  GET  ${API_ENDPOINT}/services
EOF

echo -e "${GREEN}✓ Outputs salvos em API_URL.txt${NC}"

cd ..

# ============ FASE 8: Validação e Testes de Integração ============
echo ""
echo -e "${BLUE}🧪 FASE 8: Validação e Testes de Integração${NC}"
echo "=============================================="

echo -e "${YELLOW}Aguardando 15 segundos para Lambda inicializar (cold start)...${NC}"
sleep 15

echo ""
echo "Executando validação dos endpoints..."

if bash scripts/validate_deployment.sh; then
    echo -e "${GREEN}✅ Validação passou! Deploy concluído com sucesso.${NC}"
else
    echo ""
    echo -e "${RED}============================================${NC}"
    echo -e "${RED}  ⚠️  Validação Falhou${NC}"
    echo -e "${RED}============================================${NC}"
    echo ""
    echo -e "${YELLOW}A infraestrutura foi deployada mas a validação falhou.${NC}"
    echo -e "${YELLOW}Endpoints podem estar com problema.${NC}"
    echo ""
    echo -e "${BLUE}💡 Próximos passos:${NC}"
    echo -e "   1. Verifique os logs: aws logs tail /aws/lambda/${LAMBDA_NAME} --follow"
    echo -e "   2. Teste manualmente: curl ${API_ENDPOINT}/health"
    echo -e "   3. Para remover infraestrutura: bash scripts/rollback.sh${NC}"
    echo ""
    echo -e "${YELLOW}A infraestrutura NÃO foi destruída para permitir debugging.${NC}"
    
    exit 1
fi

# ============================================
echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  ✅ Deploy Concluído com Sucesso!${NC}"
echo -e "${GREEN}============================================${NC}"
echo ""
echo -e "${BLUE}Checklist de Validação:${NC}"
echo -e "${GREEN}  ✓ Testes unitários passaram${NC}"
echo -e "${GREEN}  ✓ Lambda package criado (${ZIP_SIZE})${NC}"
echo -e "${GREEN}  ✓ Infraestrutura provisionada${NC}"
echo -e "${GREEN}  ✓ Endpoints validados${NC}"
echo ""
echo -e "${YELLOW}💡 Próximos passos:${NC}"
echo "   1. Teste os endpoints com scripts/test_api.sh"
echo "   2. Execute os testes com scripts/run_tests.sh"
echo "   3. Configure o frontend com a API_URL"
