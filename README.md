# 🔍 Lambda API Observability

API REST serverless para consulta e análise de logs, métricas e anomalias. Parte da plataforma de observabilidade centralizada.

## 📋 Visão Geral

A Lambda API é o backend da plataforma de observabilidade, fornecendo endpoints para:
- **Consulta de logs** com filtros avançados
- **Agregação de métricas** em tempo real e pré-calculadas
- **Detecção de anomalias** com 4 algoritmos diferentes
- **Listagem de serviços** monitorados (auto-discovery)

### Arquitetura

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Frontend   │────▶│  API Gateway │────▶│  Lambda API │
│   (React)   │     │   (REST)     │     │  (Python)   │
└─────────────┘     └──────────────┘     └──────┬──────┘
                                                  │
                                                  ▼
                                         ┌─────────────────┐
                                         │    DynamoDB     │
                                         │  (4 tabelas)    │
                                         └─────────────────┘
```

### Clean Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Interface Layer                      │
│  lambda_function.py (API Gateway Handler)               │
│  - Endpoints REST                                       │
│  - Request/Response transformação                       │
│  - CORS configuration                                   │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                  Application Layer                      │
│  use_cases/                                             │
│  - QueryLogsUseCase                                     │
│  - AggregateMetricsUseCase (on-demand fallback)        │
│  - DetectPatternsUseCase (4 algorithms)                │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                    Domain Layer                         │
│  domain/entities/                                       │
│  - LogEntry (structured log)                            │
│  - MetricDataPoint (time-series)                        │
│  - DetectedPattern (anomaly)                            │
│  - Service (monitored service)                          │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                Infrastructure Layer                     │
│  infrastructure/adapters/                               │
│  - DynamoDBRepository (CRUD operations)                 │
│  - CloudWatchRepository (metrics enrichment)            │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Endpoints REST

### Base URL
```
https://4w4dmecaff.execute-api.sa-east-1.amazonaws.com/dev
```

### 1. Health Check

```http
GET /health
```

**Response 200:**
```json
{
  "status": "healthy",
  "service": "observability-api"
}
```

---

### 2. Query Logs

Consulta logs com filtros avançados.

```http
GET /logs/query?service_name={service}&start_time={iso}&end_time={iso}&level={level}&limit={n}
```

**Query Parameters:**
| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `service_name` | string | ✅ | Nome do serviço |
| `start_time` | ISO 8601 | ✅ | Início do período |
| `end_time` | ISO 8601 | ✅ | Fim do período |
| `level` | enum | ❌ | `ERROR\|WARN\|INFO\|DEBUG` |
| `status` | enum | ❌ | `success\|error` |
| `endpoint` | string | ❌ | Filtro por endpoint |
| `limit` | integer | ❌ | Max resultados (default: 100) |

**Exemplo:**
```bash
curl "https://api.example.com/dev/logs/query?\
service_name=weather-api&\
start_time=2025-11-23T00:00:00Z&\
end_time=2025-11-23T23:59:59Z&\
level=ERROR&\
limit=50"
```

**Response 200:**
```json
{
  "logs": [
    {
      "timestamp": "2025-11-23T14:30:00.123Z",
      "service_name": "weather-api",
      "trace_id": "abc123-def456",
      "level": "ERROR",
      "message": "Database connection timeout",
      "duration_ms": 5000,
      "status": "error",
      "endpoint": "/api/weather/city/3543204",
      "error_type": "TimeoutError",
      "metadata": {
        "city_id": "3543204",
        "retry_count": 3
      }
    }
  ],
  "count": 42,
  "next_token": null
}
```

**Use Case:** `QueryLogsUseCase`
- Query DynamoDB `observability-logs` table
- Filter by service, time range, level, status
- Supports pagination

---

### 3. Aggregate Metrics

Obtém métricas agregadas (pre-calculated ou on-demand).

```http
GET /metrics?service_name={service}&start_time={iso}&end_time={iso}&metric_type={type}&period={period}
```

**Query Parameters:**
| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `service_name` | string | ✅ | Nome do serviço |
| `start_time` | ISO 8601 | ✅ | Início do período |
| `end_time` | ISO 8601 | ✅ | Fim do período |
| `metric_type` | enum | ✅ | Ver tipos abaixo |
| `period` | enum | ❌ | `1m\|5m\|15m\|1h\|1d` (default: 5m) |

**Metric Types:**
- `count` - Número de requests
- `avg_duration` - Latência média
- `error_rate` - Taxa de erros (%)
- `p95_duration` - Percentil 95 de latência
- `p99_duration` - Percentil 99 de latência

**Exemplo:**
```bash
curl "https://api.example.com/dev/metrics?\
service_name=weather-api&\
start_time=2025-11-23T14:00:00Z&\
end_time=2025-11-23T15:00:00Z&\
metric_type=p95_duration&\
period=5m"
```

**Response 200:**
```json
{
  "service_name": "weather-api",
  "metric_type": "p95_duration",
  "period": "5m",
  "data_points": [
    {
      "timestamp": "2025-11-23T14:00:00Z",
      "value": 450.5,
      "count": 145
    },
    {
      "timestamp": "2025-11-23T14:05:00Z",
      "value": 520.3,
      "count": 152
    }
  ],
  "total_count": 297
}
```

**Use Case:** `AggregateMetricsUseCase`
- **Strategy 1:** Query pre-aggregated metrics from `observability-metrics` table
- **Strategy 2 (Fallback):** Calculate on-demand from raw logs if no pre-aggregation exists
- Supports time-bucketing for charts

---

### 4. Detect Patterns (Real-Time)

Detecta anomalias em tempo real.

```http
GET /patterns?service_name={service}&lookback_minutes={n}&pattern_types={types}
```

**Query Parameters:**
| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `service_name` | string | ✅ | Nome do serviço |
| `lookback_minutes` | integer | ❌ | Janela de análise (default: 30) |
| `pattern_types` | string | ❌ | Tipos separados por vírgula |

**Pattern Types:**
- `error_spike` - Aumento súbito de erros
- `latency_spike` - Aumento de latência
- `traffic_drop` - Queda de tráfego
- `endpoint_degradation` - Degradação por endpoint

**Exemplo:**
```bash
curl "https://api.example.com/dev/patterns?\
service_name=weather-api&\
lookback_minutes=60&\
pattern_types=error_spike,latency_spike"
```

**Response 200:**
```json
{
  "patterns": [
    {
      "pattern_type": "error_spike",
      "severity": "warning",
      "service_name": "weather-api",
      "detected_at": "2025-11-23T14:30:00Z",
      "description": "Error rate spiked to 12% (threshold: 5%)",
      "affected_endpoint": "/api/weather/city/*",
      "baseline_value": 0.02,
      "current_value": 0.12,
      "threshold": 0.05
    }
  ],
  "analyzed_period_minutes": 60
}
```

**Use Case:** `DetectPatternsUseCase`
- **Algorithm 1:** Error Rate Spike (threshold: 5%)
- **Algorithm 2:** Latency Spike (threshold: 2x baseline)
- **Algorithm 3:** Traffic Drop (threshold: 50% drop)
- **Algorithm 4:** Endpoint Degradation (per-endpoint analysis)

---

### 5. Patterns History

Consulta histórico de anomalias detectadas.

```http
GET /patterns/history?service_name={service}&start_time={iso}&end_time={iso}&severity={severity}
```

**Query Parameters:**
| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `service_name` | string | ✅ | Nome do serviço |
| `start_time` | ISO 8601 | ✅ | Início do período |
| `end_time` | ISO 8601 | ✅ | Fim do período |
| `severity` | enum | ❌ | `low\|medium\|high\|critical` |

**Response 200:**
```json
{
  "patterns": [
    {
      "timestamp": "2025-11-23T14:30:00Z",
      "pattern_type": "error_spike",
      "severity": "warning",
      "description": "Error rate spiked to 12%"
    }
  ],
  "count": 5
}
```

---

### 6. List Services

Lista todos os serviços monitorados (auto-discovery).

```http
GET /services?status={status}
```

**Query Parameters:**
| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `status` | enum | ❌ | `active\|inactive` |

**Response 200:**
```json
{
  "services": [
    {
      "service_name": "weather-api",
      "log_group_name": "/aws/lambda/weather-api",
      "status": "active",
      "first_seen": "2025-11-20T10:00:00Z",
      "last_seen": "2025-11-23T14:30:00Z",
      "total_logs": 145230,
      "metadata": {
        "type": "lambda",
        "auto_registered": true
      }
    }
  ],
  "count": 3
}
```

---

## 🗄️ Tabelas DynamoDB

### 1. observability-logs

Logs brutos.

**Keys:**
```
PK: SERVICE#{service_name}
SK: LOG#{timestamp}
```

**GSIs:**
- `level-index` (level, timestamp)
- `status-index` (status, timestamp)

### 2. observability-metrics

Métricas pré-agregadas.

**Keys:**
```
PK: SERVICE#{service_name}
SK: METRIC#{period}#{timestamp}
```

### 3. observability-patterns

Anomalias detectadas.

**Keys:**
```
PK: SERVICE#{service_name}
SK: PATTERN#{timestamp}
```

**GSI:**
- `severity-index` (severity, timestamp)

### 4. observability-services

Catálogo de serviços.

**Keys:**
```
PK: SERVICE
SK: SERVICE#{service_name}
```

---

## 🧪 Testes

### Testes Unitários
```bash
bash scripts/run_tests.sh unit
```

**Cobertura:** 49% (12 testes)

### Testes de Integração
```bash
bash scripts/run_tests.sh integration
```

**Cobertura:** 17 endpoints testados ✅

### Testes E2E
```bash
bash scripts/run_tests.sh all
```

---

## 📦 Deploy

```bash
# 1. Ativar ambiente virtual
source .venv/bin/activate

# 2. Instalar dependências
pip install -r lambda/requirements-dev.txt

# 3. Deploy completo (testes + build + terraform)
bash scripts/deploy-main.sh
```

### Fases do Deploy:
1. ✅ Testes unitários
2. 🔧 Build Lambda package (com .venv)
3. 🔧 Terraform init/validate
4. 📋 Terraform plan
5. 🚀 Terraform apply
6. 📤 Save outputs (API_URL.txt)
7. 🧪 Validação de endpoints

---

## 🔧 Desenvolvimento

### Estrutura de Diretórios

```
lambda-api-observability/
├── lambda/
│   ├── lambda_function.py          # API Gateway handler
│   ├── config.py                   # Environment config
│   ├── requirements.txt            # Production deps
│   ├── requirements-dev.txt        # Dev/test deps
│   ├── application/
│   │   ├── use_cases/              # Business logic
│   │   └── ports/                  # Interfaces
│   ├── domain/
│   │   └── entities/               # Domain models
│   ├── infrastructure/
│   │   └── adapters/               # External integrations
│   └── tests/
│       ├── unit/                   # Fast isolated tests
│       └── integration/            # API endpoint tests
├── terraform/
│   ├── main.tf                     # Lambda + API Gateway
│   ├── variables.tf
│   ├── outputs.tf
│   └── modules/
│       ├── lambda_api/
│       └── api_gateway/
└── scripts/
    ├── deploy-main.sh              # Full deployment
    ├── run_tests.sh                # Test runner
    ├── validate_deployment.sh      # Post-deploy checks
    └── rollback.sh                 # Destroy infra
```

### Adicionar Novo Endpoint

1. **Criar handler** em `lambda_function.py`:
```python
@app.get("/my-endpoint")
def my_handler():
    params = app.current_event.query_string_parameters or {}
    # ... logic
    return {"data": result}
```

2. **Criar use case** em `application/use_cases/`:
```python
class MyUseCase:
    def execute(self, request: MyRequest) -> MyResponse:
        # Business logic
        pass
```

3. **Adicionar testes** em `tests/integration/`:
```python
def test_my_endpoint(api_endpoint):
    response = requests.get(f"{api_endpoint}/my-endpoint")
    assert response.status_code == 200
```

4. **Deploy:**
```bash
bash scripts/deploy-main.sh
```

---

## 🐛 Troubleshooting

### Logs do Lambda
```bash
aws logs tail /aws/lambda/observability-dev-api --follow
```

### Verificar DynamoDB Tables
```bash
aws dynamodb list-tables --region sa-east-1
```

### Testar Endpoint Manualmente
```bash
curl https://4w4dmecaff.execute-api.sa-east-1.amazonaws.com/dev/health
```

### Rollback
```bash
bash scripts/rollback.sh
```

---

## 💰 Custos

### Estimativa Mensal (100k requests/mês):

| Recurso | Custo |
|---------|-------|
| Lambda (256 MB, 100ms avg) | $0.20 |
| API Gateway | $0.35 |
| DynamoDB (On-Demand) | $0-5 |
| CloudWatch Logs | $0.50 |
| **Total** | **$1-6/mês** |

---

## 📚 Próximos Passos

- [ ] Implementar autenticação (API Key / Cognito)
- [ ] Cache com ElastiCache Redis
- [ ] Paginação otimizada com DynamoDB cursors
- [ ] Webhooks para alertas críticos
- [ ] Export de métricas para Prometheus

---

## 🤝 Contribuindo

1. Fork o repositório
2. Crie branch (`git checkout -b feature/amazing`)
3. Commit mudanças (`git commit -m 'Add amazing feature'`)
4. Push para branch (`git push origin feature/amazing`)
5. Abra Pull Request

---

## 📄 Licença

MIT License - veja [LICENSE](LICENSE) para detalhes
