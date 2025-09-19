# AIOps Quality Project - ML Inference with Monitoring

Цей проект демонструє повний MLOps пайплайн з моніторингом якості моделі, детекцією дрейфу та автоматичним ретренуванням.

## 🏗️ Архітектура системи

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   Prometheus    │    │   Grafana       │
│   Inference     │◄───┤   Monitoring    │◄───┤   Dashboard     │
│   Service       │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐             │
         │              │      Loki       │             │
         └──────────────┤   Log Storage   │─────────────┘
                        │                 │
                        └─────────────────┘
                                 │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Great         │    │   GitLab CI     │    │   ArgoCD        │
│   Expectations  │───►│   Retrain       │───►│   GitOps        │
│   Drift Detect  │    │   Pipeline      │    │   Deploy        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 📦 Структура проекту

```
aiops-quality-project/
├── app/
│  └── main.py              # FastAPI inference сервіс
├── model/
│  └── train.py             # Скрипт тренування моделі
├── helm/
│  ├── Chart.yaml           # Helm чарт
│  └── values.yaml
├── argocd/
│  └── application.yaml     # ArgoCD застосунок
├── grafana/
│  └── dashboards.json      # Grafana дашборди
├── prometheus/
│  └── additionalScrapeConfigs.yaml # Prometheus конфіг
├── .gitlab-ci.yml          # CI/CD пайплайн
└── README.md
```

## 🚀 Швидкий старт

### 1. Підготовка середовища

```bash
# Клонування репозиторію
git clone https://gitlab.com/your-username/aiops-quality-project.git
cd aiops-quality-project
```

### 2. Локальний запуск

```bash
# Запуск FastAPI сервісу
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Перевірка здоров'я сервісу
curl http://localhost:8000/health
```

### 3. Тестування API

```bash
# Запит передбачення
curl -X POST "http://localhost:8000/predict" \
     -H "Content-Type: application/json" \
     -d '{
       "features": [1.0, 2.0, 3.0, 4.0],
       "request_id": "test-123"
     }'

# Перегляд метрик
curl http://localhost:8000/metrics

# Інформація про модель
curl http://localhost:8000/model/info
```

## 🎯 Деплой у Kubernetes

### 1. Підготовка кластеру

```bash
# Створення namespace
kubectl create namespace ml-inference

# Встановлення Prometheus Operator (якщо потрібен)
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack -n monitoring --create-namespace

# Встановлення ArgoCD
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

### 2. Деплой через Helm

```bash
# Збірка Docker образу
docker build -t your-registry.com/ml-inference:latest .
docker push your-registry.com/ml-inference:latest

# Деплой через Helm
helm install ml-inference ./helm \
  --namespace ml-inference \
  --create-namespace \
  --set image.repository=your-registry.com/ml-inference \
  --set image.tag=latest
```

### 3. Налаштування ArgoCD

```bash
# Застосування ArgoCD application
kubectl apply -f argocd/application.yaml

# Отримання пароля ArgoCD
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d

# Port forwarding для ArgoCD UI
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

## 📊 Моніторинг та логування

### Grafana Dashboard

1. **Port forwarding для Grafana:**
```bash
kubectl port-forward svc/prometheus-grafana -n monitoring 3000:80
```

2. **Відкрийте http://localhost:3000** (admin/prom-operator)

3. **Імпортуйте дашборд:** використайте файл `grafana/dashboards.json`

### Prometheus метрики

Доступні метрики:
- `ml_predictions_total` - загальна кількість передбачень
- `ml_prediction_duration_seconds` - час виконання передбачення
- `ml_drift_alerts_total` - кількість спрацювань детектора дрейфу
- `http_requests_total` - HTTP запити

### Loki логи

```bash
# Перегляд логів через kubectl
kubectl logs -l app=ml-inference -n ml-inference -f

# Запит до Loki
curl -G -s "http://loki:3100/loki/api/v1/query_range" \
  --data-urlencode 'query={app="ml-inference"}'
```

## 🔄 Процес ретренування

### 1. Автоматичне спрацювання

Коли детектор дрейфу виявляє аномалію, він автоматично:
1. Логує подію дрейфу
2. Відправляє webhook до GitLab CI
3. Запускає job `retrain-model`

### 2. Ручний запуск

```bash
# Через GitLab UI або API
curl -X POST \
  -F token=YOUR_TRIGGER_TOKEN \
  -F ref=main \
  -F "variables[TRIGGER_SOURCE]=manual" \
  "https://gitlab.com/api/v4/projects/PROJECT_ID/trigger/pipeline"
```

### 3. Локальне тренування

```bash
# Запуск тренування локально
cd model
python train.py

# Перевірка артефактів
ls -la /app/models/
cat /app/models/version.json
```

## 🧪 Тестування дрейфу

### Генерація аномальних даних

```python
import requests
import numpy as np

# Нормальні дані
normal_data = {
    "features": [1.0, 2.0, 3.0, 4.0],
    "request_id": "normal-001"
}

# Аномальні дані (викликають дрейф)
anomaly_data = {
    "features": [10.0, 20.0, 30.0, 40.0],
    "request_id": "anomaly-001"
}

# Відправка запитів
response = requests.post("http://localhost:8000/predict", json=anomaly_data)
print(response.json())
```

### Перевірка спрацювання детектора

```bash
# Перегляд логів для пошуку повідомлень про дрейф
kubectl logs -l app=ml-inference -n ml-inference | grep "Drift detected"

# Перевірка метрик дрейфу
curl http://localhost:8000/metrics | grep ml_drift_alerts_total
```

## 🔧 Налаштування

### Змінні середовища

| Змінна | Опис | За замовчуванням |
|---------|------|------------------|
| `MODEL_PATH` | Шлях до файлу моделі | `/app/models/model.pkl` |
| `DRIFT_THRESHOLD` | Поріг для детекції дрейфу | `0.1` |
| `MIN_ACCURACY_THRESHOLD` | Мінімальна точність моделі | `0.7` |
| `RETRAIN_WEBHOOK_URL` | URL для запуску ретренування | - |
| `LOG_LEVEL` | Рівень логування | `INFO` |

### Конфігурація дрейфу

Налаштування детектора дрейфу в `values.yaml`:

```yaml
env:
  - name: DRIFT_THRESHOLD
    value: "0.05"  # Більш чутливий детектор
  - name: RETRAIN_WEBHOOK_URL
    value: "https://gitlab.com/api/v4/projects/123/trigger/pipeline"
```

## 🐛 Налагодження

### Перевірка стану подів

```bash
# Статус подів
kubectl get pods -n ml-inference

# Детальна інформація
kubectl describe pod <pod-name> -n ml-inference

# Логи пода
kubectl logs <pod-name> -n ml-inference -f
```

### Перевірка сервісів

```bash
# Статус сервісів
kubectl get svc -n ml-inference

# Port forwarding для тестування
kubectl port-forward svc/ml-inference 8000:80 -n ml-inference
```

### Перевірка метрик

```bash
# Перевірка ServiceMonitor
kubectl get servicemonitor -n ml-inference

# Перевірка target'ів у Prometheus
kubectl port-forward svc/prometheus-kube-prometheus-prometheus -n monitoring 9090:9090
# Відкрийте http://localhost:9090/targets
```

## 📈 Метрики продуктивності

### SLA метрики

- **Доступність**: > 99.9%
- **Latency P95**: < 100ms
- **Latency P99**: < 500ms
- **Error Rate**: < 0.1%

### Алерти

Налаштовані алерти в Prometheus:

1. **ML Service Down** - сервіс недоступний > 1 хвилини
2. **High Latency** - P95 latency > 1 секунди протягом 2 хвилин
3. **Drift Detected** - виявлено дрейф даних
4. **High Error Rate** - частота помилок > 5%

## 🔐 Безпека

### RBAC налаштування

```yaml
# ServiceAccount для inference сервісу
apiVersion: v1
kind: ServiceAccount
metadata:
  name: ml-inference
  namespace: ml-inference

---
# Role з мінімальними правами
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  namespace: ml-inference
  name: ml-inference
rules:
- apiGroups: [""]
  resources: ["configmaps", "secrets"]
  verbs: ["get", "list"]
```

### Network Policies

```bash
# Застосування network policy з values.yaml
helm upgrade ml-inference ./helm --set networkPolicy.enabled=true
```

### Pod Security Standards

```yaml
# Pod Security Context в values.yaml
securityContext:
  capabilities:
    drop:
    - ALL
  readOnlyRootFilesystem: false
  runAsNonRoot: true
  runAsUser: 1000
```

## 🚨 Troubleshooting

### Поширені проблеми

#### 1. Сервіс не стартує

**Симптоми:**
```bash
kubectl get pods -n ml-inference
# NAME                           READY   STATUS    RESTARTS   AGE
# ml-inference-xxx               0/1     CrashLoopBackOff
```

**Діагностика:**
```bash
# Перевірка логів
kubectl logs ml-inference-xxx -n ml-inference

# Перевірка events
kubectl get events -n ml-inference --sort-by='.firstTimestamp'

# Перевірка ресурсів
kubectl top pods -n ml-inference
```

**Рішення:**
- Перевірте наявність моделі в `/app/models/`
- Перевірте правильність змінних середовища
- Збільште memory/CPU limits у values.yaml

#### 2. Prometheus не скрейпить метрики

**Діагностика:**
```bash
# Перевірка ServiceMonitor
kubectl get servicemonitor -n ml-inference -o yaml

# Перевірка аннотацій на подах
kubectl get pods -n ml-inference -o yaml | grep annotations -A 3

# Перевірка targets у Prometheus UI
kubectl port-forward svc/prometheus-operated -n monitoring 9090:9090
```

**Рішення:**
- Перевірте аннотації `prometheus.io/scrape: "true"`
- Перевірте labels у ServiceMonitor
- Перевірте namespace selectors у Prometheus config

#### 3. Дрейф не детектується

**Діагностика:**
```bash
# Перевірка логів детектора
kubectl logs -l app=ml-inference -n ml-inference | grep -i drift

# Перевірка порогу дрейфу
kubectl get pods -n ml-inference -o yaml | grep DRIFT_THRESHOLD

# Тестування з аномальними даними
curl -X POST "http://localhost:8000/predict" \
     -H "Content-Type: application/json" \
     -d '{"features": [999, 999, 999, 999]}'
```

**Рішення:**
- Зменшіть `DRIFT_THRESHOLD` для більшої чутливості
- Перевірте налаштування Great Expectations
- Перевірте webhook URL для retrain

#### 4. ArgoCD не синхронізується

**Діагностика:**
```bash
# Статус application
kubectl get application ml-inference -n argocd -o yaml

# Логи ArgoCD
kubectl logs -l app.kubernetes.io/name=argocd-application-controller -n argocd
```

**Рішення:**
- Перевірте права доступу до Git репозиторію
- Перевірте `targetRevision` у application.yaml
- Manually trigger sync у ArgoCD UI

## 🔄 CI/CD Workflow

### Процес розробки

1. **Розробка локально:**
```bash
# Створення feature branch
git checkout -b feature/new-model-version

# Розробка та тестування
python -m pytest tests/
black app/ model/

# Commit та push
git add .
git commit -m "feat: improve model accuracy"
git push origin feature/new-model-version
```

2. **Merge Request:**
- Автоматично запускається CI pipeline
- Тести, linting, building
- Code review та approval

3. **Deploy to staging:**
```bash
# Автоматично після merge до develop
# або manually через GitLab UI
```

4. **Production deploy:**
```bash
# Manual approval для production
# через GitLab UI або CLI
```

### Rollback процедура

```bash
# Через ArgoCD UI або CLI
argocd app rollback ml-inference

# Або через Helm
helm rollback ml-inference -n ml-inference

# Або через GitLab - revert commit
```

## 📊 Моніторинг бізнес-метрик

### Кастомні метрики

Додайте у `app/main.py`:

```python
# Бізнес-метрики
business_metric_counter = Counter('ml_business_predictions_total', 
                                'Business predictions', ['prediction_class'])

# У функції predict
if result['prediction'] == 1:
    business_metric_counter.labels(prediction_class='positive').inc()
else:
    business_metric_counter.labels(prediction_class='negative').inc()
```

### A/B Testing метрики

```python
# A/B тестування моделей
model_version_counter = Counter('ml_model_usage_total', 
                              'Model version usage', ['version'])

# Використання
model_version_counter.labels(version=self.model_version).inc()
```

## 📝 Чекліст деплою

- [ ] ✅ FastAPI сервіс працює локально
- [ ] ✅ Docker образ збирається успішно
- [ ] ✅ Helm чарт деплоїться в кластер
- [ ] ✅ ArgoCD синхронізує застосунок
- [ ] ✅ Prometheus збирає метрики
- [ ] ✅ Grafana показує дашборди
- [ ] ✅ Loki збирає логи
- [ ] ✅ Дрейф детектор працює
- [ ] ✅ Retrain pipeline запускається
- [ ] ✅ Health checks проходять
- [ ] ✅ Алерти налаштовані
- [ ] ✅ Документація оновлена

**Готово! 🎉 Ваш ML inference сервіс з повним моніторингом та автоматичним ретренуванням запущений!**

## 🔍 Детальна перевірка системи

### 1. Перевірка API роботи

```bash
# Health check
curl http://localhost:8000/health
# Очікуваний результат:
# {
#   "status": "healthy",
#   "model_version": "v1.0.0", 
#   "timestamp": "2024-01-15T10:30:00"
# }

# Передбачення
curl -X POST "http://localhost:8000/predict" \
     -H "Content-Type: application/json" \
     -d '{
       "features": [1.5, -0.5, 2.1, 0.8],
       "request_id": "test-001"
     }'

# Очікуваний результат:
# {
#   "prediction": 0.0,
#   "probability": 0.87,
#   "request_id": "test-001",
#   "timestamp": "2024-01-15T10:30:15",
#   "model_version": "v1.0.0"
# }
```

### 2. Перевірка логування

```bash
# Kubernetes логи
kubectl logs -l app=ml-inference -n ml-inference --tail=50

# Пошук конкретних events
kubectl logs -l app=ml-inference -n ml-inference | grep "Результат передбачення"
kubectl logs -l app=ml-inference -n ml-inference | grep "Drift detected"
```

### 3. Перевірка метрик

```bash
# Перевірка Prometheus метрик
curl http://localhost:8000/metrics | grep ml_predictions_total
curl http://localhost:8000/metrics | grep ml_drift_alerts_total

# Port forward до Prometheus
kubectl port-forward svc/prometheus-kube-prometheus-prometheus -n monitoring 9090:9090

# Запити в Prometheus UI:
# - ml_predictions_total
# - rate(ml_predictions_total[1m])
# - ml_prediction_duration_seconds
# - ml_drift_alerts_total
```

### 4. Тестування детектора дрейфу

```bash
# Скрипт для генерації аномальних даних
cat << 'EOF' > test_drift.py
import requests
import json
import time

# Нормальні дані
normal_requests = [
    {"features": [1.0, 2.0, 3.0, 4.0], "request_id": f"normal-{i}"} 
    for i in range(10)
]

# Аномальні дані (викликають дрейф)
anomaly_requests = [
    {"features": [50.0, 100.0, -50.0, -100.0], "request_id": f"anomaly-{i}"} 
    for i in range(5)
]

url = "http://localhost:8000/predict"

print("Відправка нормальних запитів...")
for req in normal_requests:
    response = requests.post(url, json=req)
    print(f"Response: {response.json()}")
    time.sleep(0.5)

print("\nВідправка аномальних запитів для тригеру дрейфу...")
for req in anomaly_requests:
    response = requests.post(url, json=req)
    print(f"Response: {response.json()}")
    time.sleep(1)

print("\nПеревірте логи на наявність 'Drift detected'")
EOF

python test_drift.py
```

### 5. Перевірка GitLab CI retrain

```bash
# Перевірка webhook endpoint (якщо налаштований)
curl -X POST \
  -F token=$CI_JOB_TOKEN \
  -F ref=main \
  -F "variables[TRIGGER_SOURCE]=drift_detector" \
  "$CI_API_V4_URL/projects/$CI_PROJECT_ID/trigger/pipeline"

# Перевірка статусу pipeline в GitLab UI
# https://gitlab.com/your-username/aiops-quality-project/-/pipelines
```