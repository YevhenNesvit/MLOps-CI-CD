# 🚀 ML Inference Service - Docker Containerization Project

Проект демонструє контейнеризацію PyTorch ML-сервісу з порівнянням "важкого" та оптимізованого Docker образів.

## 📁 Структура проекту

```
lesson-3/
├── 📜 install_dev_tools.sh    # Скрипт підготовки середовища
├── 🐍 export_model.py         # Експорт MobileNetV2 в TorchScript
├── 🤖 inference.py            # ML inference сервіс
├── 📦 model.pt               # TorchScript модель (генерується)
├── 🐳 Dockerfile.fat         # "Важкий" Docker образ
├── 🎯 Dockerfile.slim        # Оптимізований Docker образ  
├── 📊 comparison.txt         # Порівняльний звіт
└── 📖 README.md             # Цей файл
```

## 🔧 Швидкий старт

### 1️⃣ Підготовка середовища

```bash
# Надання прав на виконання
chmod +x install_dev_tools.sh

# Запуск скрипта встановлення (Ubuntu/Debian)
./install_dev_tools.sh

# Перезапуск сесії для Docker
newgrp docker
```

### 2️⃣ Створення моделі

```bash
# Експорт MobileNetV2 моделі
python3 export_model.py
```

### 3️⃣ Тестування inference локально

```bash
# Створення тестового зображення
python3 inference.py --create-sample

# Запуск класифікації
python3 inference.py --image sample_image.jpg --top-k 3

# JSON вихід
python3 inference.py --image sample_image.jpg --json
```

## 🐳 Побудова Docker образів

### Fat образ (повний функціонал)

```bash
# Збірка fat образу
sudo docker build -f Dockerfile.fat -t ml-service:fat .

# Перевірка розміру
sudo docker images ml-service:fat

# Запуск з тестовим зображенням
sudo docker run --rm -v $(pwd):/data ml-service:fat --image /data/sample_image.jpg
```

### Slim образ (оптимізований)

```bash
# Збірка slim образу
sudo docker build -f Dockerfile.slim -t ml-service:slim .

# Перевірка розміру  
sudo docker images ml-service:slim

# Запуск
sudo docker run --rm -v $(pwd):/data ml-service:slim --image /data/sample_image.jpg
```

## 🎯 Приклади використання

### CLI інтерфейс

```bash
# Базове використання
python3 inference.py --image photo.jpg

# Топ-5 класів
python3 inference.py --image photo.jpg --top-k 5

# Використання GPU (якщо доступне)
python3 inference.py --image photo.jpg --device cuda

# JSON формат виводу
python3 inference.py --image photo.jpg --json
```

### Docker контейнери

```bash
# Fat образ
sudo docker run --rm -v $(pwd)/images:/app/images ml-service:fat --image images/cat.jpg

# Slim образ
sudo docker run --rm -v $(pwd)/images:/app/images ml-service:slim --image images/cat.jpg

# Інтерактивний режим (тільки fat)
sudo docker run -it --rm ml-service:fat /bin/bash
```

### Типові проблеми

**1. Помилка "model.pt not found"**
```bash
# Експортуйте модель
python3 export_model.py
```

**2. Docker permission denied**
```bash
# Додайте користувача до групи docker
sudo usermod -aG docker $USER
newgrp docker
```

**3. Out of memory під час збірки**
```bash
# Збільште Docker memory limit
# або збирайте slim образ окремо
```

**4. Slow inference**
```bash
# Перевірте device
python3 inference.py --d cpu  # Примусово CPU
python3 inference.py --d cuda # Примусово GPU
```

## ⚙️ Конфігурація

### Кастомізація моделі

Для використання іншої моделі, змініть `export_model.py`:

```python
# Замість MobileNetV2
model = models.resnet50(pretrained=True)
# або
model = models.efficientnet_b0(pretrained=True)
```

## 📈 Performance моніторинг

### Вимірювання швидкості

```bash
# Benchmark inference
time python3 inference.py --image test.jpg

# Docker benchmark
time docker run --rm -v $(pwd):/data ml-service:slim --image /data/test.jpg
```

### Моніторинг ресурсів

```bash
# CPU/Memory usage
sudo docker stats ml-service-container

# Детальна статистика
sudo docker run --rm -v $(pwd):/data ml-service:slim --image /data/test.jpg 2>&1 | grep "ms"
```

### Best practices

- ✅ Non-root користувач в контейнерах
- ✅ Мінімальні базові образи
- ✅ Регулярні оновлення залежностей
- ✅ Сканування на вразливості

## 📚 Додаткові ресурси

### Документація
- [PyTorch TorchScript](https://pytorch.org/docs/stable/jit.html)
- [Docker Multi-stage builds](https://docs.docker.com/develop/dev-best-practices/dockerfile_best-practices/#use-multi-stage-builds)
- [MobileNetV2 Paper](https://arxiv.org/abs/1801.04381)

### Корисні команди

```bash
# Очищення Docker ресурсів
sudo docker system prune -af

# Експорт/імпорт образів
sudo docker save ml-service:slim | gzip > ml-service-slim.tar.gz
gunzip -c ml-service-slim.tar.gz | docker load

# Інспекція образу
sudo docker inspect ml-service:slim
```

## 📝 Ліцензія

Цей проект використовує MIT ліцензію. Дивіться `LICENSE` файл для деталей.