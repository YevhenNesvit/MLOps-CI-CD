# MLOps ArgoCD Demo

Цей проект демонструє розгортання ArgoCD через Terraform та налаштування GitOps для автоматичного деплою MLflow у Kubernetes кластері.

## 📋 Зміст

- [Структура проекту](#структура-проекту)
- [Передумови](#передумови)
- [Швидкий старт](#швидкий-старт)
- [Розгортання ArgoCD](#розгортання-argocd)
- [Доступ до ArgoCD UI](#доступ-до-argocd-ui)
- [Налаштування GitOps Application](#налаштування-gitops-application)
- [Перевірка деплою](#перевірка-деплою)
- [Доступ до MLflow](#доступ-до-mlflow)
- [Очищення ресурсів](#очищення-ресурсів)

## 🏗️ Структура проекту

```
mlops-argocd-demo/
├── argocd/
│   ├── main.tf              # Основна конфігурація Terraform
│   ├── variables.tf         # Змінні
│   ├── outputs.tf           # Виходи
│   ├── terraform.tf         # Провайдери та версії
│   ├── backend.tf           # Конфігурація бекенду
│   └── values/
│       └── argocd-values.yaml  # Конфігурація ArgoCD Helm чарту
└── README.md               # Цей файл
```

## 🔧 Передумови

1. **AWS CLI** налаштований з відповідними правами доступу
2. **Terraform** >= 1.0
3. **kubectl** налаштований для роботи з EKS кластером
4. **Helm** >= 3.0
5. Працюючий **EKS кластер** (створений раніше)

## 🚀 Швидкий старт

### 1. Клонування репозиторію

```bash
git clone <your-repo-url>
cd mlops-argocd-demo
```

### 2. Налаштування змінних (опційно)

Ви можете передати змінні через змінні середовища:

```bash
export TF_VAR_cluster_name="your-eks-cluster-name"
export TF_VAR_aws_region="us-east-1"
```

Або використати дефолтні значення:
- `cluster_name` = "my-eks-cluster"
- `aws_region` = "us-east-1"  

## 📦 Розгортання ArgoCD

### 1. Ініціалізація Terraform

```bash
cd argocd
terraform init
```

### 2. Планування змін

```bash
terraform plan
```

### 3. Застосування конфігурації

```bash
terraform apply
```

Підтвердіть застосування, введіть `yes` коли буде запропоновано.

### 4. Перевірка встановлення

```bash
# Перевірити namespace
kubectl get namespace infra-tools

# Перевірити поди ArgoCD
kubectl get pods -n infra-tools

# Переконатися, що всі поди запущені
kubectl wait --for=condition=Ready pod --all -n infra-tools --timeout=300s
```

## 🌐 Доступ до ArgoCD UI

### 1. Port-forward до ArgoCD server

```bash
kubectl port-forward svc/argocd-server -n infra-tools 8080:80
```

### 2. Відкрийте браузер

Перейдіть за адресою: http://localhost:8080

### 3. Логін

- **Username**: `admin`
- **Password**: 

Отримайте початковий пароль:

```bash
kubectl -n infra-tools get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d && echo
```

## 🔄 Налаштування GitOps Application

### 1. Застосування MLflow Application

```bash
kubectl apply -f https://raw.githubusercontent.com/YevhenNesvit/mlflow-gitops/main/application.yaml
```

### 2. Перевірка в ArgoCD UI

1. Відкрийте ArgoCD UI за адресою http://localhost:8080
2. Ви побачите нову Application під назвою `mlflow`
3. Натисніть на неї, щоб переглянути деталі
4. Application автоматично синхронізується завдяки налаштуванню `automated sync`

### 3. Моніторинг синхронізації

```bash
# Перевірити статус Application
kubectl get application mlflow -n infra-tools

# Переглянути деталі
kubectl describe application mlflow -n infra-tools
```

## ✅ Перевірка деплою

### 1. Перевірити namespace та ресурси

```bash
# Переглянути всі namespace
kubectl get namespaces

# Перевірити поди MLflow
kubectl get pods -n mlflow

# Перевірити сервіси
kubectl get services -n mlflow

# Перевірити PVC (Persistent Volume Claims)
kubectl get pvc -n mlflow
```

### 2. Переглянути статус подів

```bash
# Детальна інформація про поди
kubectl describe pods -n mlflow

# Логи MLflow
kubectl logs -l app.kubernetes.io/name=mlflow -n mlflow
```

## 🎯 Доступ до MLflow

### 1. Port-forward до MLflow

```bash
kubectl port-forward svc/mlflow -n mlflow 5000:5000
```

### 2. Відкрийте MLflow UI

Перейдіть за адресою: http://localhost:5000

## 🔍 Корисні команди

### ArgoCD CLI (опційно)

```bash
# Встановлення ArgoCD CLI
curl -sSL -o argocd-linux-amd64 https://github.com/argoproj/argo-cd/releases/latest/download/argocd-linux-amd64
sudo install -m 555 argocd-linux-amd64 /usr/local/bin/argocd

# Логін через CLI
argocd login localhost:8080

# Список applications
argocd app list

# Синхронізація application
argocd app sync mlflow
```

### Troubleshooting

```bash
# Переглянути події в namespace
kubectl get events -n mlflow --sort-by='.lastTimestamp'

# Переглянути стан ArgoCD Application
kubectl get application mlflow -n infra-tools -o yaml

# Перезапустити поди ArgoCD (якщо потрібно)
kubectl rollout restart deployment argocd-server -n infra-tools
```

## 🗑️ Очищення ресурсів

### 1. Видалення MLflow Application

```bash
kubectl delete application mlflow -n infra-tools
```

### 2. Видалення ArgoCD через Terraform

```bash
cd argocd
terraform destroy
```

### 3. Видалення namespace (якщо потрібно)

```bash
kubectl delete namespace mlflow
kubectl delete namespace infra-tools
```

## 📚 Додаткова інформація

### Git репозиторій з application.yaml

- **URL**: Замініть на URL вашого Git репозиторію
- **Гілка**: `main`
- **Шлях**: `mlflow-gitops/application.yaml`

### Налаштування Helm values

Ви можете змінити конфігурацію MLflow, редагуючи секцію `helm.values` у файлі `application.yaml`. ArgoCD автоматично застосує зміни після push до Git репозиторію.

### Моніторинг змін

ArgoCD автоматично відслідковує зміни у Git репозиторії кожні 3 хвилини (за замовчуванням) та застосовує їх завдяки налаштуванню `automated sync`.

## 🎉 Вітаємо!

Ви успішно:
- ✅ Розгорнули ArgoCD через Terraform
- ✅ Налаштували GitOps workflow
- ✅ Автоматично задеплоїли MLflow через ArgoCD
- ✅ Отримали доступ до обох сервісів

Тепер ви можете використовувати цю архітектуру для автоматизації деплоїв інших застосунків через GitOps підхід.