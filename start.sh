#!/bin/bash
# Скрипт для запуска приложения

echo "Запуск системы мониторинга судов в порту..."

# Проверка виртуального окружения
if [ ! -d "venv" ]; then
    echo "Создание виртуального окружения..."
    python3 -m venv venv
fi

# Активация виртуального окружения
echo "Активация виртуального окружения..."
source venv/bin/activate

# Установка зависимостей
echo "Установка зависимостей..."
cd backend
pip install -r requirements.txt

# Запуск сервера
echo "Запуск сервера на http://localhost:8000"
cd ..
python3 -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
