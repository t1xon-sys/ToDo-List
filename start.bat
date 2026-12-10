@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ToDo

if not exist venv\Scripts\python.exe (
    echo Создаю виртуальное окружение...
    python -m venv venv || (echo ОШИБКА: не найден Python 3.10+ & pause & exit /b 1)
)

venv\Scripts\python -c "import fastapi, uvicorn" 2>nul || (
    echo Устанавливаю зависимости...
    venv\Scripts\python -m pip install -r requirements.txt || (echo ОШИБКА установки & pause & exit /b 1)
)

venv\Scripts\python launcher.py
if errorlevel 1 pause
