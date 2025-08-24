# EKS with VPC Terraform Infrastructure

Цей проєкт створює повноцінну інфраструктуру AWS з VPC та EKS кластером використовуючи офіційні Terraform модулі.

## Структура проєкту

```
eks-vpc-cluster/
├── main.tf              # Головний файл з викликами модулів
├── variables.tf         # Змінні кореневого рівня
├── outputs.tf          # Виводи кореневого рівня
├── terraform.tf        # Налаштування провайдерів
├── backend.tf          # Налаштування backend
├── vpc/                # Модуль VPC
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── terraform.tf
│   └── backend.tf
├── eks/                # Модуль EKS
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── terraform.tf
│   └── backend.tf
└── README.md
```

## Що створюється

1. **VPC інфраструктура**:
   - VPC з CIDR 10.0.0.0/16
   - 3 публічних підмережі
   - 3 приватних підмережі
   - NAT Gateway для приватних підмереж
   - Internet Gateway

2. **EKS кластер**:
   - EKS кластер версії 1.28
   - Дві node groups:
     - `cpu-nodes`: t3.medium інстанси (1-2 ноди)
     - `small-nodes`: t3.small інстанси (1-2 ноди)
   - Всі необхідні IAM ролі та політики

## Підготовка

1. Створіть S3 бакет для Terraform state:
```bash
aws s3 mb s3://your-terraform-state-bucket --region us-east-1
```

2. Замініть `your-terraform-state-bucket` у файлах `backend.tf` на ім'я вашого бакета.

3. Переконайтеся, що у вас налаштований AWS CLI:
```bash
aws configure
```

## Розгортання

1. Ініціалізація:
```bash
terraform init
```

2. Планування:
```bash
terraform plan
```

3. Застосування:
```bash
terraform apply
```

## Підключення до кластера

Після успішного створення кластера:

```bash
aws eks --region us-east-1 update-kubeconfig --name my-eks-cluster
kubectl get nodes
```

Ви маєте побачити ноди з обох node groups.

## Очищення ресурсів

⚠️ **ВАЖЛИВО**: Не забудьте видалити ресурси після тестування:

```bash
terraform destroy
```

## Налаштування

Основні змінні можна змінити у `variables.tf`:

- `aws_region`: регіон AWS (за замовчуванням: us-east-1)
- `cluster_name`: ім'я кластера (за замовчуванням: my-eks-cluster)

Додаткові налаштування доступні у відповідних модулях `vpc/` та `eks/`.