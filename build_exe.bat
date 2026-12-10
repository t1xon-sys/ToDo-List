@echo off
chcp 65001 >nul
cd /d "%~dp0"

for %%F in (requirements.txt launcher.py icon.ico app\main.py static\index.html) do (
    if not exist "%%F" (
        echo ОШИБКА: не найден %%F
        echo Этот батник должен лежать в корне проекта, рядом с папками app и static.
        pause & exit /b 1
    )
)

if not exist venv\Scripts\python.exe (
    python -m venv venv || (echo ОШИБКА: не найден Python & pause & exit /b 1)
)

venv\Scripts\python -m pip install -r requirements.txt pyinstaller || (echo ОШИБКА: не удалось установить зависимости & pause & exit /b 1)

venv\Scripts\python -m PyInstaller --noconfirm --clean --onefile --name ToDo --icon icon.ico ^
    --add-data "static;static" --collect-submodules uvicorn launcher.py || (echo ОШИБКА сборки, см. текст выше & pause & exit /b 1)

echo.
echo Готово: %~dp0dist\ToDo.exe
pause
