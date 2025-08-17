#!/bin/bash

# install_dev_tools.sh - Скрипт для підготовки середовища DevOps та ML-розробки
# Автор: DevOps Engineer
# Дата: $(date +%Y-%m-%d)

set -e  # Зупинити виконання при помилці

LOG_FILE="install.log"
PYTHON_MIN_VERSION="3.9"

# Функція логування
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Функція перевірки версії Python
check_python_version() {
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
        PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
        PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)
        
        if [[ $PYTHON_MAJOR -gt 3 || ($PYTHON_MAJOR -eq 3 && $PYTHON_MINOR -ge 9) ]]; then
            return 0
        fi
    fi
    return 1
}

# Функція перевірки наявності команди
command_exists() {
    command -v "$1" &> /dev/null
}

# Функція перевірки Python пакету
python_package_exists() {
    python3 -c "import $1" &> /dev/null
}

log "=== Початок встановлення середовища розробки ==="

# Оновлення системних пакетів
log "Оновлення списку пакетів..."
sudo apt update

# Встановлення базових інструментів
log "Встановлення базових інструментів..."
sudo apt install -y curl wget apt-transport-https ca-certificates gnupg lsb-release

# Перевірка та встановлення Docker
if command_exists docker; then
    DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | tr -d ',')
    log "Docker вже встановлено: версія $DOCKER_VERSION"
else
    log "Встановлення Docker..."
    
    # Додавання офіційного GPG ключа Docker
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
    
    # Додавання репозиторію Docker
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    # Встановлення Docker
    sudo apt update
    sudo apt install -y docker-ce docker-ce-cli containerd.io
    
    # Додавання користувача до групи docker
    sudo usermod -aG docker $USER
    
    log "Docker успішно встановлено"
fi

# Перевірка та встановлення Docker Compose
if command_exists docker-compose; then
    COMPOSE_VERSION=$(docker-compose --version | cut -d' ' -f3 | tr -d ',')
    log "Docker Compose вже встановлено: версія $COMPOSE_VERSION"
else
    log "Встановлення Docker Compose..."
    
    # Завантаження останньої версії Docker Compose
    COMPOSE_VERSION=$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep 'tag_name' | cut -d'"' -f4)
    sudo curl -L "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    
    log "Docker Compose успішно встановлено: версія $COMPOSE_VERSION"
fi

# Перевірка та встановлення Python
if check_python_version; then
    PYTHON_VERSION=$(python3 --version)
    log "$PYTHON_VERSION вже встановлено і відповідає вимогам (>= $PYTHON_MIN_VERSION)"
else
    log "Встановлення Python >= $PYTHON_MIN_VERSION..."
    
    # Встановлення залежностей для збірки Python
    sudo apt install -y build-essential libssl-dev zlib1g-dev libbz2-dev \
        libreadline-dev libsqlite3-dev wget curl llvm libncurses5-dev \
        libncursesw5-dev xz-utils tk-dev libffi-dev liblzma-dev python3-openssl git
    
    # Встановлення pyenv
    if ! command_exists pyenv; then
        curl https://pyenv.run | bash
        export PATH="$HOME/.pyenv/bin:$PATH"
        eval "$(pyenv init -)"
        eval "$(pyenv virtualenv-init -)"
        
        # Додавання pyenv до .bashrc
        echo 'export PATH="$HOME/.pyenv/bin:$PATH"' >> ~/.bashrc
        echo 'eval "$(pyenv init -)"' >> ~/.bashrc
        echo 'eval "$(pyenv virtualenv-init -)"' >> ~/.bashrc
    fi
    
    # Встановлення Python 3.9
    pyenv install 3.9.16
    pyenv global 3.9.16
    
    log "Python 3.9.16 успішно встановлено через pyenv"
fi

# Перевірка та встановлення pip
if command_exists pip3; then
    PIP_VERSION=$(pip3 --version)
    log "pip вже встановлено: $PIP_VERSION"
else
    log "Встановлення pip..."
    curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py
    python3 get-pip.py
    rm get-pip.py
    log "pip успішно встановлено"
fi

# Оновлення pip до останньої версії
log "Оновлення pip до останньої версії..."
python3 -m pip install --upgrade pip

# Встановлення Python бібліотек
PYTHON_PACKAGES=("torch" "torchvision" "pillow" "django")

for package in "${PYTHON_PACKAGES[@]}"; do
    if python_package_exists "$package"; then
        PACKAGE_VERSION=$(python3 -c "import $package; print($package.__version__)" 2>/dev/null || echo "версія невизначена")
        log "Пакет $package вже встановлено: $PACKAGE_VERSION"
    else
        log "Встановлення пакету $package..."
        python3 -m pip install "$package"
        log "Пакет $package успішно встановлено"
    fi
done

# Фінальна перевірка версій
log "=== Фінальна перевірка встановлених інструментів ==="

if command_exists docker; then
    DOCKER_VERSION=$(docker --version)
    log "✓ $DOCKER_VERSION"
else
    log "✗ Docker не встановлено"
fi

if command_exists docker-compose; then
    COMPOSE_VERSION=$(docker-compose --version)
    log "✓ $COMPOSE_VERSION"
else
    log "✗ Docker Compose не встановлено"
fi

if check_python_version; then
    PYTHON_VERSION=$(python3 --version)
    log "✓ $PYTHON_VERSION"
else
    log "✗ Python >= $PYTHON_MIN_VERSION не встановлено"
fi

if command_exists pip3; then
    PIP_VERSION=$(pip3 --version | cut -d' ' -f1-2)
    log "✓ $PIP_VERSION"
else
    log "✗ pip не встановлено"
fi

# Перевірка Python пакетів
for package in "${PYTHON_PACKAGES[@]}"; do
    if python_package_exists "$package"; then
        PACKAGE_VERSION=$(python3 -c "import $package; print('$package', $package.__version__)" 2>/dev/null || echo "$package встановлено")
        log "✓ $PACKAGE_VERSION"
    else
        log "✗ Пакет $package не встановлено"
    fi
done

log "=== Встановлення завершено ==="
log "Примітка: Якщо Docker був щойно встановлений, можливо знадобиться перезапуск сесії для використання Docker без sudo"

echo ""
echo "Встановлення завершено! Перегляньте $LOG_FILE для детальної інформації."
echo "Якщо Docker був щойно встановлений, виконайте: newgrp docker або перезайдіть в систему."