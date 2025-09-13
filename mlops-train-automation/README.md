# MLOps Training Pipeline Automation

Цей проєкт реалізує автоматизовану систему тренування ML моделей з використанням AWS Step Functions, Lambda та GitLab CI/CD.

## 🏗️ Архітектура

```
GitLab CI → AWS Step Functions → Lambda (Validate) → Lambda (Log Metrics)
     ↓              ↓                    ↓                    ↓
 Git Push    State Machine         Data Validation     CloudWatch Metrics
```

### Компоненти:

1. **Step Function** - оркеструє пайплайн тренування
2. **Lambda Functions**:
   - `validate` - валідація вхідних даних
   - `log_metrics` - логування метрик та результатів
3. **GitLab CI** - автоматичний запуск при push
4. **Terraform** - управління інфраструктурою

## 📁 Структура проєкту

```
mlops-train-automation/
├── terraform/
│   ├── main.tf              # Основна Terraform конфігурація
│   ├── variables.tf         # Змінні Terraform
│   └── lambda/
│       ├── validate.py      # Код Lambda для валідації
│       ├── log_metrics.py   # Код Lambda для логування
│       ├── validate.zip     # Архів Lambda функції
│       └── log_metrics.zip  # Архів Lambda функції
├── .gitlab-ci.yml           # GitLab CI конфігурація
├── README.md               # Документація
```

## 🚀 Швидкий старт

### 1. Підготовка Lambda архівів

```bash
# Перейдіть в директорію lambda
cd terraform/lambda

# Створіть архіви для Lambda функцій
zip validate.zip validate.py
zip log_metrics.zip log_metrics.py

# Перевірте створені архіви
ls -la *.zip
```

### 2. Розгортання інфраструктури через Terraform

```bash
# Перейдіть в директорію terraform
cd terraform

# Ініціалізуйте Terraform
terraform init

# Перегляньте план розгортання
terraform plan

# Застосуйте конфігурацію
terraform apply
```

**Важливо**: Переконайтесь, що у вас налаштовані AWS credentials:

```bash
# Через AWS CLI
aws configure

# Або через змінні оточення
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"
```

### 3. Ручний запуск Step Function

#### Через AWS Console:
1. Відкрийте [AWS Step Functions Console](https://console.aws.amazon.com/states/)
2. Знайдіть State Machine: `mlops-train-automation-training-pipeline`
3. Натисніть "Start execution"
4. Вставте наступний JSON:

```json
{
  "source": "manual",
  "commit": "abc123",
  "timestamp": "2024-01-15T10:00:00Z",
  "user": "developer"
}
```

#### Через AWS CLI:

```bash
# Отримайте ARN Step Function
STEP_FUNCTION_ARN=$(aws stepfunctions list-state-machines \
  --query "stateMachines[?name=='mlops-train-automation-training-pipeline'].stateMachineArn" \
  --output text)

# Запустіть виконання
aws stepfunctions start-execution \
  --state-machine-arn "$STEP_FUNCTION_ARN" \
  --name "manual-test-$(date +%s)" \
  --input '{
    "source": "manual",
    "commit": "test123",
    "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"
  }'
```

## ⚙️ Налаштування GitLab CI

### 1. Налаштування змінних в GitLab

Перейдіть в **Settings → CI/CD → Variables** вашого GitLab проєкту та додайте:

| Variable | Value | Protected | Masked |
|----------|--------|-----------|---------|
| `AWS_ACCESS_KEY_ID` | your-aws-access-key | ✅ | ✅ |
| `AWS_SECRET_ACCESS_KEY` | your-aws-secret-key | ✅ | ✅ |
| `AWS_ACCOUNT_ID` | your-aws-account-id | ✅ | ❌ |
| `AWS_DEFAULT_REGION` | us-east-1 | ❌ | ❌ |

### 2. Альтернатива: OIDC (рекомендовано для production)

Замість ключів доступу, налаштуйте OIDC:

```yaml
# Додайте в .gitlab-ci.yml
id_tokens:
  GITLAB_OIDC_TOKEN:
    aud: https://gitlab.com
```

### 4. Як працює GitLab CI

Pipeline складається з 3 етапів:

1. **validate** - перевірка синтаксису Terraform
2. **deploy** - розгортання інфраструктури (тільки main, manual)
3. **train** - запуск Step Function з тренуванням

**Автоматичні тригери:**
- Push в `main`, `develop` або `feature/*` гілки → запуск тренування
- Scheduled pipeline → щоденне тренування
- Manual trigger → ручний запуск

## 📊 Приклади JSON параметрів

### GitLab CI автоматичний запуск:
```json
{
  "source": "gitlab-ci",
  "commit": "a1b2c3d",
  "pipeline_id": "12345",
  "branch": "main",
  "project_url": "https://gitlab.com/user/project",
  "triggered_by": "developer@company.com",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Запланований запуск:
```json
{
  "source": "scheduled",
  "commit": "a1b2c3d",
  "pipeline_id": "12346",
  "branch": "main",
  "scheduled": true,
  "timestamp": "2024-01-15T02:00:00Z"
}
```

### Ручний запуск:
```json
{
  "source": "manual",
  "commit": "a1b2c3d",
  "user": "john.doe",
  "timestamp": "2024-01-15T14:20:00Z"
}
```

## 🔍 Моніторинг та логування

### CloudWatch Logs:
- `/aws/lambda/mlops-train-automation-validate` - логи валідації
- `/aws/lambda/mlops-train-automation-log-metrics` - логи метрик
- `/aws/stepfunctions/mlops-train-automation-training-pipeline` - логи Step Function

### CloudWatch Metrics:
- `MLOps/Training/DataQualityScore` - якість даних
- `MLOps/Training/ModelAccuracy` - точність моделі

### Перевірка статусу виконання:

```bash
# Список останніх виконань
aws stepfunctions list-executions \
  --state-machine-arn "$STEP_FUNCTION_ARN" \
  --max-items 5

# Деталі конкретного виконання
aws stepfunctions describe-execution \
  --execution-arn "arn:aws:states:region:account:execution:name:execution-name"
```

## 🛠️ Розробка та тестування

### Локальне тестування Lambda:

```python
# Тест validate.py
python3 -c "
import json
from validate import lambda_handler
result = lambda_handler({
    'source': 'test',
    'commit': 'local'
}, {})
print(json.dumps(result, indent=2))
"
```

### Валідація Terraform:

```bash
cd terraform
terraform fmt -check
terraform validate
terraform plan
```

### Тестування Step Function локально:

```bash
# Використовуйте AWS SAM для локального тестування
sam local start-api
```

## 🔧 Налаштування та кастомізація

### Зміна параметрів Lambda:

Відредагуйте `terraform/variables.tf`:

```hcl
variable "lambda_timeout" {
  default = 600  # 10 хвилин
}

variable "lambda_memory" {
  default = 512  # 512 MB
}
```

### Додавання нових кроків в Step Function:

Відредагуйте `main.tf`, секцію `aws_sfn_state_machine`:

```json
{
  "ValidateData": {
    "Next": "PreprocessData"
  },
  "PreprocessData": {
    "Type": "Task",
    "Resource": "arn:aws:lambda:...:function:preprocess",
    "Next": "LogMetrics"
  }
}
```

### Налаштування різних середовищ:

```bash
# Для dev середовища
terraform workspace new dev
terraform workspace select dev
terraform apply -var="environment=dev"

# Для prod середовища
terraform workspace new prod
terraform workspace select prod
terraform apply -var="environment=prod"
```

## 📈 Метрики та аналітика

Step Function автоматично збирає наступні метрики:

- **ExecutionTime** - час виконання пайплайну
- **ExecutionsFailed** - кількість неуспішних виконань
- **ExecutionsSucceeded** - кількість успішних виконань
- **ExecutionsTimedOut** - кількість виконань з таймаутом

Lambda функції збирають кастомні метрики:
- **DataQualityScore** - оцінка якості даних (0-1)
- **ModelAccuracy** - точність моделі (0-1)
- **RecordsProcessed** - кількість оброблених записів

## 🚨 Troubleshooting

### Поширені помилки:

1. **Lambda timeout**
   ```
   Task timed out after X.XX seconds
   ```
   **Рішення**: Збільшіть `lambda_timeout` в `variables.tf`

2. **Permission denied**
   ```
   User is not authorized to perform: stepfunctions:StartExecution
   ```
   **Рішення**: Перевірте IAM ролі та політики в GitLab CI змінних

3. **State machine not found**
   ```
   StateMachine Does Not Exist
   ```
   **Рішення**: Переконайтесь, що Terraform успішно застосований

### Логи для діагностики:

```bash
# CloudWatch Logs
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/mlops"
aws logs get-log-events --log-group-name "/aws/lambda/mlops-train-automation-validate" --log-stream-name "latest"

# Step Functions історія
aws stepfunctions get-execution-history --execution-arn "your-execution-arn"
```

## 📋 Чек-лист розгортання

- [ ] AWS credentials налаштовані
- [ ] Lambda архіви створені (`validate.zip`, `log_metrics.zip`)
- [ ] Terraform ініціалізований та застосований
- [ ] GitLab CI змінні налаштовані
- [ ] Step Function успішно створена
- [ ] Тест ручного запуску пройшов
- [ ] GitLab CI pipeline запускається при push
- [ ] CloudWatch логи доступні
- [ ] Метрики відображаються в CloudWatch

## 🔒 Безпека

### Рекомендації:

1. **Використовуйте IAM ролі з мінімальними правами**
2. **Активуйте CloudTrail для аудиту**
3. **Налаштуйте VPC для Lambda функцій (опціонально)**
4. **Використовуйте AWS Secrets Manager для чутливих даних**
5. **Регулярно оновлюйте Python runtime для Lambda**

### Приклад безпечної конфігурації:

```hcl
# В main.tf додайте
resource "aws_lambda_function" "validate" {
  # ... інші параметри
  
  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [aws_security_group.lambda_sg.id]
  }
  
  environment {
    variables = {
      LOG_LEVEL = "INFO"
      STAGE     = var.environment
    }
  }
}
```