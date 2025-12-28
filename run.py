import sys
import os
import subprocess
import argparse
from pathlib import Path
import uvicorn

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def check_dependencies():
    print("Проверка зависимостей...")

    required_packages = [
        'fastapi',
        'uvicorn',
        'sqlalchemy',
        'alembic',
        'psycopg2-binary',
        'pandas',
        'matplotlib',
        'seaborn',
        'python-jose',
        'passlib',
        'pytest'
    ]

    missing = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)

    if missing:
        print(f"Отсутствуют пакеты: {', '.join(missing)}")
        print("Установите их с помощью: pip install -r requirements.txt")
        return False

    print("Все зависимости установлены")
    return True


def setup_database():
    print("\n Настройка базы данных...")

    alembic_dir = Path("alembic")
    if not alembic_dir.exists():
        print("Создание структуры миграций...")
        os.system("alembic init alembic")

    print("Применение миграций...")
    result = os.system("alembic upgrade head")

    if result == 0:
        print(" База данных настроена")
        return True
    else:
        print(" Ошибка настройки базы данных")
        return False


def run_tests():
    print("\n Запуск тестов...")

    test_cmd = [
        sys.executable, "-m", "pytest",
        "tests/",
        "-v",
        "--tb=short",
        "--cov=app",
        "--cov-report=term-missing"
    ]

    result = subprocess.run(test_cmd)

    if result.returncode == 0:
        print(" Все тесты пройдены")
        return True
    else:
        print(" Некоторые тесты не пройдены")
        return False


def run_server(host="0.0.0.0", port=8000, reload=True):
    print(f"\n Запуск сервера на http://{host}:{port}")
    print(" Документация: http://localhost:8000/docs")
    print(" Нажмите Ctrl+C для остановки")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
        access_log=True
    )


def create_admin_user():
    print("\n Создание административного пользователя...")

    from app.database import SessionLocal
    from app.crud import create_user
    from app.schemas import UserCreate

    db = SessionLocal()
    try:
        admin_user = UserCreate(
            username="admin",
            email="admin@library.ru",
            password="Admin123!",
            first_name="Администратор",
            last_name="Библиотеки",
            role="admin"
        )

        existing = db.query("User").filter_by(username="admin").first()
        if not existing:
            create_user(db, admin_user)
            print(" Администратор создан: admin / Admin123!")
        else:
            print(" Администратор уже существует")
    except Exception as e:
        print(f" Ошибка создания администратора: {e}")
    finally:
        db.close()


def main():
    """Основная функция"""
    parser = argparse.ArgumentParser(description="Библиотечный API - система управления библиотекой")
    parser.add_argument('--setup', action='store_true', help='Настроить проект с нуля')
    parser.add_argument('--test', action='store_true', help='Запустить тесты')
    parser.add_argument('--migrate', action='store_true', help='Применить миграции')
    parser.add_argument('--host', default='0.0.0.0', help='Хост сервера')
    parser.add_argument('--port', type=int, default=8000, help='Порт сервера')
    parser.add_argument('--no-reload', action='store_true', help='Отключить автоматическую перезагрузку')

    args = parser.parse_args()

    print("=" * 60)
    print(" БИБЛИОТЕЧНЫЙ API - ФИНАЛЬНЫЙ ПРОЕКТ")
    print("=" * 60)
    print(" Студент: Спиридонов В.Д")
    print(" Дисциплина: Спецглавы баз данных")
    print(" Преподаватель: Геннадий Осипов")
    print(" Дата: Декабрь 2025")
    print("=" * 60)

    if args.setup:
        print("\n️ Полная настройка проекта...")
        if not check_dependencies():
            return 1
        if not setup_database():
            return 1
        create_admin_user()
        print("\n Проект настроен!")

    if args.migrate:
        setup_database()

    if args.test:
        if not run_tests():
            return 1

    if not any([args.setup, args.test, args.migrate]):
        # Просто запуск сервера
        run_server(
            host=args.host,
            port=args.port,
            reload=not args.no_reload
        )

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n Сервер остановлен пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"\n Критическая ошибка: {e}")
        sys.exit(1)