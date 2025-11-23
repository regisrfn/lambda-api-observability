#!/bin/bash

# ============================================
#   Rollback Lambda API Observability
#   Remove toda infraestrutura provisionada
# ============================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo -e "${RED}============================================${NC}"
echo -e "${RED}  ⚠️  ROLLBACK - Lambda API Observability${NC}"
echo -e "${RED}============================================${NC}"
echo ""

# Confirm destruction
echo -e "${YELLOW}ATENÇÃO: Esta operação irá DESTRUIR todos os recursos:${NC}"
echo "  • Lambda Function (observability-dev-api)"
echo "  • API Gateway (observability-dev-api)"
echo "  • IAM Roles e Policies"
echo "  • CloudWatch Log Groups"
echo ""
echo -e "${RED}Esta ação é IRREVERSÍVEL!${NC}"
echo ""

read -p "Confirma a destruição da infraestrutura? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo -e "${GREEN}✓ Rollback cancelado${NC}"
    exit 0
fi

echo ""
echo -e "${YELLOW}Executando terraform destroy...${NC}"
echo ""

cd terraform

terraform destroy -auto-approve

cd ..

echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  ✅ Rollback Concluído${NC}"
echo -e "${GREEN}============================================${NC}"
echo ""
echo -e "${BLUE}Infraestrutura removida com sucesso.${NC}"
echo -e "${BLUE}Para fazer novo deploy: bash scripts/deploy-main.sh${NC}"
echo ""
