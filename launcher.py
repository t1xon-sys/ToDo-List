"""Лаунчер ToDo: запускает сервер и открывает приложение в браузере.

Работает и как обычный скрипт (python launcher.py), и внутри .exe от PyInstaller.
Файл БД todo.db хранится рядом с .exe (или рядом с этим скриптом).
"""
import json
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PREFERRED_PORT = 8080

# Папка, где лежит .exe (или launcher.py) — туда кладём базу данных.
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

# Важно задать путь к БД ДО импорта app: database.py читает его при импорте.
# Иначе в .exe база создалась бы во временной папке и стёрлась после закрытия.
os.environ.setdefault("TODO_DB_PATH", str(BASE_DIR / "todo.db"))


def is_our_app(port: int) -> bool:
    """Проверяет, не запущен ли уже наш сервер на этом порту."""
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/tasks/stats", timeout=1) as r:
            return "total" in json.loads(r.read())
    except Exception:
        return False


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((HOST, port)) != 0


def pick_port() -> int:
    if port_is_free(PREFERRED_PORT):
        return PREFERRED_PORT
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def open_browser_when_ready(url: str, port: int) -> None:
    for _ in range(100):  # ждём до ~10 секунд
        if not port_is_free(port):
            webbrowser.open(url)
            return
        time.sleep(0.1)


def main() -> None:
    # Уже запущено (второй клик по иконке) — просто открываем браузер.
    if is_our_app(PREFERRED_PORT):
        webbrowser.open(f"http://{HOST}:{PREFERRED_PORT}")
        return

    port = pick_port()
    url = f"http://{HOST}:{port}"

    import uvicorn
    from app.main import app

    print("=" * 50)
    print("  Личный трекер задач запущен")
    print(f"  Адрес:  {url}")
    print(f"  База:   {os.environ['TODO_DB_PATH']}")
    print("  Чтобы остановить — закройте это окно")
    print("=" * 50)

    threading.Thread(target=open_browser_when_ready, args=(url, port), daemon=True).start()
    uvicorn.run(app, host=HOST, port=port, log_level="warning")


if __name__ == "__main__":
    main()
