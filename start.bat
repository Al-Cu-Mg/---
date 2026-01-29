@echo off
REM Скрипт для запуска приложения на Windows

echo Запуск системы мониторинга судов в порту...

REM Проверка виртуального окружения
if not exist "venv" (
    echo Создание виртуального окружения...
    python -m venv venv
)

REM Активация виртуального окружения
echo Активация виртуального окружения...
call venv\Scripts\activate.bat

REM Установка зависимостей
echo Установка зависимостей...
cd backend
pip install -r requirements.txt

REM Запуск сервера
echo Запуск сервера на http://localhost:8000
cd ..
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

pause
