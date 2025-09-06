# MLOps Experiments with MLflow and PushGateway

Цей проєкт демонструє MLOps pipeline з трекінгом експериментів через MLflow, логуванням метрик у Prometheus PushGateway та автоматичним розгортанням через ArgoCD.

## 📁 Структура проєкту

```
mlops-experiments/
├── argocd/
│   ├── applications/
│   │   ├── mlflow.yaml                 # MLflow Tracking Server
│   │   ├── minio.yaml                  # MinIO для зберігання артефактів  
│   │   ├── postgres.yaml               # PostgreSQL для метаданих MLflow
│   │   ├── mlflow-secrets.yaml         # Секрети для MLflow
│   │   └── pushgateway.yaml            # Prometheus PushGateway
├── experiments/
│   ├── train_and_push.py              # Скрипт тренування з логуванням
│   └── requirements.txt               # Python залежності
├── best_model/                        # Найкраща модель (генерується автоматично)
│   ├── model.pkl
│   └── model_info.txt
└── README.md
```

## 🚀 Розгортання інфраструктури

### Порядок розгортання через ArgoCD

**Важливо**: Переконайтеся, що у всіх файлах `argocd/applications/` правильно вказано URL вашого Git репозиторію замість `https://your-git-repo.com/mlops-experiments.git`

Застосуйте всі ArgoCD applications у правильному порядку:

```bash
# 1. Спочатку розгорніть MinIO та PostgreSQL
kubectl apply -f argocd/applications/minio.yaml
kubectl apply -f argocd/applications/postgres.yaml

# 2. Зачекайте, поки сервіси будуть готові
kubectl wait --for=condition=available --timeout=300s deployment/minio -n mlflow
kubectl wait --for=condition=available --timeout=300s deployment/postgres-postgresql -n mlflow

# 3. Створіть секрети та MLflow
kubectl apply -f argocd/applications/mlflow-secrets.yaml  
kubectl apply -f argocd/applications/mlflow.yaml

# 4. Розгорніть PushGateway
kubectl apply -f argocd/applications/pushgateway.yaml
```

### 2. Перевірка розгортання

```bash
# Перевірка всіх подів
kubectl get pods -n mlflow
kubectl get pods -n monitoring

# Перевірка сервісів
kubectl get svc -n mlflow
kubectl get svc -n monitoring

# Логи MLflow
kubectl logs -f deployment/mlflow-tracking-server -n mlflow
```

## 🔗 Port-Forward для доступу

### MLflow UI
```bash
kubectl port-forward svc/mlflow-tracking-server 5000:5000 -n mlflow
```
Відкрийте http://localhost:5000

### PushGateway
```bash
kubectl port-forward svc/prometheus-pushgateway 9091:9091 -n monitoring  
```
Відкрийте http://localhost:9091

### MinIO Console (опціонально)
```bash
kubectl port-forward svc/minio 9001:9001 -n mlflow
```
Відкрийте http://localhost:9001 (minio/minio123)

## 🧪 Запуск експериментів

### 1. Підготовка середовища

```bash
# Встановити залежності
cd experiments/
pip install -r requirements.txt

# Налаштувати змінні середовища
export MLFLOW_TRACKING_URI=http://localhost:5000
export PUSHGATEWAY_URL=http://localhost:9091
```

### 2. Запуск тренування

```bash
python train_and_push.py
```

Скрипт виконує наступне:
- ✅ Завантажує датасет Iris
- ✅ Тренує 6 різних моделей (Random Forest + Logistic Regression з різними параметрами)
- ✅ Логує параметри, метрики та артефакти в MLflow
- ✅ Пушить accuracy та loss у PushGateway з мітками run_id
- ✅ Знаходить найкращу модель за accuracy
- ✅ Зберігає найкращу модель у `best_model/`

### 3. Очікуваний вивід

```
🎯 MLflow Experiments with PushGateway Integration
============================================================
MLflow Tracking URI: http://localhost:5000
PushGateway URL: http://localhost:9091

🔗 Testing connections...
✅ MLflow connection successful
✅ PushGateway connection successful

📊 Loading Iris dataset...
Train samples: 120, Test samples: 30

🔄 Running experiment 1/6: RandomForest
📊 Run 1a2b3c4d: Accuracy=0.9667, Loss=0.0892
✅ Pushed metrics to PushGateway for run 1a2b3c4d

...

🏆 Best model: Run 5f6g7h8i with accuracy 1.0000
💾 Best model saved to best_model/

🎉 Experiments completed successfully!
```

## 📊 Перегляд результатів

### 1. MLflow UI
- Відкрийте http://localhost:5000
- Перегляньте експерименти `iris_classification_experiments`
- Порівняйте метрики, параметри та артефакти

### 2. Grafana (метрики з PushGateway)

У Grafana → Explore → Prometheus виконайте запити:

```promql
# Accuracy всіх експериментів
mlflow_accuracy

# Loss всіх експериментів  
mlflow_loss

# Найкраща accuracy
max(mlflow_accuracy)

# Accuracy по типу моделі
mlflow_accuracy{model_type="classifier"}
```

### 3. PushGateway UI
- Відкрийте http://localhost:9091
- Переглянь усі metrics з job `mlflow_experiments`

## 🔧 Корисні команди

### Перезапуск MLflow
```bash
kubectl rollout restart deployment/mlflow-tracking-server -n mlflow
```

### Очистка експериментів
```bash
# Видалення experiment через MLflow UI або:
python -c "import mlflow; mlflow.delete_experiment('1')"
```

### Перевірка метрик у PushGateway
```bash
curl http://localhost:9091/metrics | grep mlflow
```

### Логи компонентів
```bash
# MLflow logs
kubectl logs -f deployment/mlflow-tracking-server -n mlflow

# PushGateway logs  
kubectl logs -f deployment/prometheus-pushgateway -n monitoring

# MinIO logs
kubectl logs -f deployment/minio -n mlflow

# PostgreSQL logs
kubectl logs -f deployment/postgres-postgresql -n mlflow
```

### Відновлення після помилок
```bash
# Якщо MLflow не може підключитися до БД
kubectl delete pod -l app=mlflow-tracking-server -n mlflow

# Якщо MinIO bucket не створюється автоматично
kubectl exec -it deployment/minio -n mlflow -- mc mb /data/mlflow-artifacts
```

## 📈 Метрики та моніторинг

### MLflow Метрики
- **accuracy**: Точність моделі на тестовому наборі
- **loss**: Логарифмічна втрата (log loss)
- **train_samples**: Кількість тренувальних зразків
- **test_samples**: Кількість тестових зразків

### Prometheus Метрики
- **mlflow_accuracy{run_id, model_type}**: Точність експерименту
- **mlflow_loss{run_id, model_type}**: Втрата експерименту

### Grafana Dashboard Query Examples
```promql
# Порівняння accuracy різних моделей
mlflow_accuracy by (model_type)

# Тренд accuracy по часу  
mlflow_accuracy[5m]

# Кращі 3 результати
topk(3, mlflow_accuracy)

# Середня accuracy по типу моделі
avg by (model_type) (mlflow_accuracy)
```

## 🔒 Безпека та налаштування

### Credentials (для production змініть!)
- **MinIO**: `minio/minio123`
- **PostgreSQL**: `postgres/postgres123`
- **MLflow**: без аутентифікації (додайте за потреби)

### Рекомендації для production:
1. Використовуйте Kubernetes Secrets замість plaintext паролів
2. Налаштуйте TLS/SSL для всіх сервісів
3. Додайте аутентифікацію до MLflow
4. Використовуйте PersistentVolumes для production workloads
5. Налаштуйте backup для PostgreSQL та MinIO

## 🐛 Troubleshooting

### Проблема: MLflow не може підключитися до PostgreSQL
```bash
# Перевірте, чи працює PostgreSQL
kubectl get pods -n mlflow | grep postgres

# Перевірте connection string
kubectl get secret mlflow-secrets -n mlflow -o yaml

# Перевірте network policies
kubectl describe networkpolicy -n mlflow
```

### Проблема: Артефакти не зберігаються в MinIO
```bash
# Перевірте MinIO доступність
kubectl port-forward svc/minio 9000:9000 -n mlflow

# Перевірте bucket
kubectl exec -it deployment/minio -n mlflow -- mc ls /data/

# Створіть bucket вручну якщо потрібно
kubectl exec -it deployment/minio -n mlflow -- mc mb /data/mlflow-artifacts
```

### Проблема: PushGateway не отримує метрики
```bash
# Перевірте connectivity
curl -X POST http://localhost:9091/metrics/job/test

# Перевірте firewall rules
kubectl get networkpolicy -n monitoring

# Перевірте pod logs
kubectl logs -f deployment/prometheus-pushgateway -n monitoring
```

### Проблема: ArgoCD не синхронізується
```bash
# Перевірте ArgoCD applications
kubectl get applications -n argocd

# Force sync application
argocd app sync mlflow --force

# Перевірте resource conflicts  
kubectl describe application mlflow -n argocd
```

## 📸 Скриншоти

Після успішного запуску ви повинні побачити:

### MLflow UI
- Список експериментів з різними run'ами
- Порівняння метрик (accuracy, loss)
- Збережені моделі та артефакти
- Графіки та візуалізації

### Grafana Explore
- Метрики `mlflow_accuracy` та `mlflow_loss`
- Часові ряди експериментів
- Порівняння різних моделей
- Custom dashboards

### PushGateway
- Список всіх pushed метрик
- Статус last push для кожного job
- Raw Prometheus metrics format

## 🎯 Результати

Після виконання завдання у вас буде:

✅ **Повністю автоматизований MLOps pipeline**
- MLflow для experiment tracking
- MinIO для зберігання артефактів
- PostgreSQL для метаданих
- ArgoCD для декларативного розгортання

✅ **Інтеграція з Prometheus екосистемою**
- PushGateway для збору метрик
- Prometheus для зберігання метрик
- Grafana для візуалізації

✅ **Автоматичний вибір найкращої моделі**
- Порівняння різних алгоритмів
- Автоматичне збереження best model
- Детальна інформація про модель

✅ **Production-ready архітектура**
- Kubernetes-native розгортання
- Scalable та fault-tolerant
- Моніторинг та observability

---

## 📞 Підтримка

Якщо у вас виникли проблеми:
1. Перевірте всі pod'и: `kubectl get pods --all-namespaces`
2. Подивіться логи: `kubectl logs <pod-name> -n <namespace>`
3. Перевірте network connectivity між сервісами
4. Переконайтеся, що всі secrets створені правильно

**Happy ML Engineering! 🚀**