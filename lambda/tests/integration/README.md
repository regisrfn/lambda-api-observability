# Testes de Integração - Observability Platform

Este diretório contém testes de integração para a plataforma de observabilidade.

## Estrutura dos Testes

### 1. `test_api_endpoints.py`
**Tipo:** Integration tests (API)  
**Marca:** `@pytest.mark.integration`  
**Propósito:** Valida todos os endpoints da API de observability

**Endpoints testados:**
- `GET /health` - Health check
- `GET /logs/query` - Query logs com filtros (service_name, time range, level, status)
- `GET /metrics` - Métricas agregadas (count, avg_duration, error_rate, p95, p99)
- `GET /patterns` - Detecção de padrões e anomalias
- `GET /patterns/history` - Histórico de padrões

**Validações:**
- Status codes corretos
- Estrutura de resposta válida
- Validação de parâmetros obrigatórios
- Tratamento de erros
- CORS headers
- Performance (<2s para health check, <30s para queries)

**Como executar:**
```bash
pytest lambda/tests/integration/test_api_endpoints.py -v
```

---

### 2. `test_log_ingestion_e2e.py` ⭐ **NOVO**
**Tipo:** End-to-end tests (Full pipeline)  
**Marca:** `@pytest.mark.integration @pytest.mark.e2e @pytest.mark.slow`  
**Propósito:** Valida o pipeline completo de ingestão de logs

**Pipeline testado:**
```
Application → CloudWatch Logs → Subscription Filter → Lambda Ingestor → DynamoDB → API Query
```

**Testes disponíveis:**

#### `test_observability_platform_health`
- Quick health check da API
- Não requer aplicação externa

#### `test_end_to_end_log_ingestion` ⏱️ ~30s
- Gera logs via aplicação de teste (default: weather-forecast API)
- Aguarda 30s para ingestão completa
- Consulta API de observability
- Valida que logs foram ingestados corretamente
- Verifica estrutura dos logs (timestamp, service_name, trace_id, level, message)

#### `test_trace_correlation_e2e` ⏱️ ~30s
- Valida flat tracing (múltiplos logs compartilham trace_id)
- Agrupa logs por trace_id
- Confirma correlação entre logs do mesmo request

#### `test_log_volume_optimization_e2e` ⏱️ ~35s
- Gera múltiplos requests (3x)
- Valida que NÃO há span logs duplicados
- Confirma otimização de volume (≤2 logs/request)
- Analisa distribuição de logs por trace

**Configuração via environment variables:**
```bash
# URLs das APIs
export OBSERVABILITY_API_URL="https://szcszohdub.execute-api.sa-east-1.amazonaws.com/dev"
export TEST_APP_URL="https://u8r56xdgog.execute-api.sa-east-1.amazonaws.com/dev"

# Service name da aplicação de teste
export TEST_APP_SERVICE_NAME="api-lambda-weather-forecast"

# Endpoint que gera logs
export TEST_APP_ENDPOINT="/api/cities/neighbors/3550308"
```

**Como executar:**
```bash
# Apenas health check (rápido)
pytest lambda/tests/integration/test_log_ingestion_e2e.py::test_observability_platform_health -v

# Teste E2E completo (lento - ~30s cada)
pytest lambda/tests/integration/test_log_ingestion_e2e.py::test_end_to_end_log_ingestion -v -s

# Todos os testes E2E
pytest lambda/tests/integration/test_log_ingestion_e2e.py -v -s

# Excluir testes lentos
pytest lambda/tests/integration/test_log_ingestion_e2e.py -v -m "not slow"
```

---

## Pytest Markers

Os testes usam markers para categorização:

- `@pytest.mark.unit` - Testes unitários (rápidos, isolados)
- `@pytest.mark.integration` - Testes de integração (requerem infraestrutura deployada)
- `@pytest.mark.e2e` - Testes end-to-end (pipeline completo)
- `@pytest.mark.slow` - Testes lentos (>10s, aguardam processamento assíncrono)

**Filtrar por marker:**
```bash
# Apenas testes de integração (excluir e2e)
pytest -v -m "integration and not e2e"

# Apenas testes rápidos
pytest -v -m "not slow"

# Apenas testes E2E
pytest -v -m "e2e"
```

---

## Pré-requisitos

### Para `test_api_endpoints.py`
✅ API de observability deployada  
✅ Variável de ambiente `API_ENDPOINT` ou arquivo `API_URL.txt`

### Para `test_log_ingestion_e2e.py`
✅ API de observability deployada  
✅ Aplicação de teste deployada (com logs enviando para CloudWatch)  
✅ CloudWatch Logs Subscription Filter configurado  
✅ Lambda Ingestor com permissões corretas  
✅ DynamoDB tables criadas

**Verificar subscription filter:**
```bash
aws logs describe-subscription-filters \
  --log-group-name /aws/lambda/api-lambda-weather-forecast
```

---

## CI/CD Integration

### Executar testes em pipeline
```bash
# Fast tests (unit + integration API only)
pytest lambda/tests -v -m "not slow" --tb=short

# Full integration (incluindo E2E)
pytest lambda/tests/integration -v --tb=short

# Apenas E2E (validação pós-deploy)
pytest lambda/tests/integration/test_log_ingestion_e2e.py -v
```

### Timeouts recomendados
- Health check: 10s
- API endpoints: 30s
- E2E tests: 60s (inclui 30s de wait para ingestão)

---

## Troubleshooting

### Teste E2E falha: "Should have application logs"

**Causas comuns:**
1. **Subscription filter não está ativo**
   ```bash
   aws logs describe-subscription-filters --log-group-name <LOG_GROUP>
   ```

2. **Lambda ingestor sem permissões**
   ```bash
   aws lambda get-policy --function-name observability-dev-ingestor
   ```

3. **Aguardar mais tempo**
   - Aumentar `INGESTION_WAIT_TIME` para 45s ou 60s

4. **Service name incorreto**
   - Verificar no DynamoDB qual service_name está sendo usado
   ```bash
   aws dynamodb scan --table-name observability-dev-logs --limit 5
   ```

### Teste E2E falha: "trace_id should not be empty"

**Causa:** Logs não têm `correlation_id` (Powertools não configurado)

**Solução:**
- Aplicação deve usar AWS Lambda Powertools com correlation_id
- Verificar que `@logger.inject_lambda_context` está aplicado
- Parser mapeia `correlation_id` → `trace_id`

### Query retorna 0 logs

**Debug:**
1. Verificar timestamp format (deve ser ISO: `2025-11-23T04:00:00Z`)
2. Verificar service_name exato
3. Aumentar time range (±5 min)
4. Consultar DynamoDB diretamente para confirmar dados

---

## Boas Práticas

### Ao adicionar novo teste E2E:
1. ✅ Marcar com `@pytest.mark.e2e` e `@pytest.mark.slow`
2. ✅ Adicionar prints descritivos para debug
3. ✅ Documentar tempo esperado de execução
4. ✅ Usar variáveis de ambiente para configuração
5. ✅ Validar estrutura completa dos logs (não apenas count)

### Ao modificar parser/ingestor:
1. ✅ Executar testes E2E após deploy
2. ✅ Validar que trace_id ainda funciona
3. ✅ Verificar volume de logs (otimização)
4. ✅ Confirmar campos obrigatórios presentes

---

## Métricas de Sucesso

**Pipeline saudável quando:**
- ✅ Logs aparecem na API em <30s após geração
- ✅ trace_id presente em 100% dos logs de aplicação
- ✅ Logs agrupados corretamente por trace_id (flat tracing)
- ✅ Volume otimizado: ≤2 logs/request (sem span duplicado)
- ✅ 0% de erros no Lambda Ingestor
- ✅ API responde em <2s para queries simples

**Alertas configurar se:**
- ❌ Ingestão demora >60s
- ❌ >10% logs sem trace_id
- ❌ >5% erros no ingestor
- ❌ API timeout >30s
