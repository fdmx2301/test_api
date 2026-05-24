# Test Structure API

REST API для управления организационной структурой компании: подразделения и сотрудники.

## Стек

- **FastAPI** - веб-фреймворк
- **SQLAlchemy 2 (async)** + **asyncpg** - работа с БД
- **PostgreSQL 16** - база данных
- **Alembic** - миграции
- **Pydantic v2** - валидация данных
- **Docker** + **docker-compose** - контейнеризация
- **pytest** + **pytest-asyncio** - тесты

---

## Структура проекта

```
test_api/
├─ app/
│  ├─ api/                          # HTTP-слой: роутеры FastAPI
│  │  ├─ departments.py
│  │  └─ employees.py
│  ├─ core/                         # инфраструктура
│  │  ├─ config.py                  # настройки через pydantic-settings
│  │  ├─ database.py
│  │  ├─ enums.py
│  │  ├─ exceptions.py
│  │  └─ logging.py
│  ├─ entrypoints/                  # точки входа
│  │  ├─ main.py                    # FastAPI app, запуск uvicorn
│  │  └─ migrate.py                 # команды alembic
│  ├─ models/                       # SQLAlchemy ORM-модели
│  │  ├─ department.py
│  │  └─ employee.py
│  ├─ repositories/                 # слой БД: запросы
│  │  ├─ department.py
│  │  └─ employee.py
│  ├─ schemas/                      # Pydantic схемы
│  │  ├─ department.py
│  │  └─ employee.py
│  ├─ services/                     # бизнес-логика
│  │  └─ department_service.py
│  ├─ tests/
│  │  ├─ conftest.py
│  │  └─ test_departments.py
│  └─ utils/
│     └─ tree.py
├─ logs/                            # логи
├─ migrations/                      # файлы миграций
│  ├─ versions/
│  ├─ env.py
│  └─ script.py.mako
├─ .dockerignore
├─ .env.example
├─ .gitignore
├─ alembic.ini
├─ compose.yaml
├─ Dockerfile
├─ pytest.ini
├─ README.md
├─ requirements-test.txt
├─ requirements.txt
└─ setup.py
```

---

## Быстрый старт

### Через Docker

```bash
# 1. Клонировать репозиторий
git clone <repo_url>
cd test_api

# 2. Создать .env из примера
cp .env.example .env

# 3. Поднять проект (БД + миграции + API)
docker compose up --build
```

API будет доступен на http://localhost:8000

### Локальный запуск

```bash
# 1. Клонировать репозиторий
git clone <repo_url>
cd test_api

# 2. Создать виртуальное окружение
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Linux/Mac

# 3. Установить зависимости
#
# Вариант А - через setup.py (рекомендуется)
# setup.py читает requirements.txt и requirements-test.txt автоматически
# и регистрирует CLI-команды api, migrate, makemigrations
pip install -e ".[test]"
#
# Вариант Б - напрямую через pip
pip install -r requirements.txt
pip install -r requirements-test.txt

# 4. Настроить .env
cp .env.example .env

# 5. Сгенерировать и применить миграции
makemigrations "initial"   # только при первом запуске
migrate

# 6. Запустить API
api
```

---

## Переменные окружения

| Переменная | По умолчанию | Описание |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@db:5432/org_db` | URL основной БД |
| `TEST_DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@db:5432/org_db_test` | URL тестовой БД |
| `DEBUG` | `false` | Режим отладки (verbose SQL) |
| `MAX_DEPTH` | `5` | Максимальная глубина дерева подразделений |

---

## CLI-команды

После `pip install -e .` доступны команды:

| Команда | Описание |
|---|---|
| `api` | Запустить API сервер |
| `migrate` | Применить миграции (`alembic upgrade head`) |
| `makemigrations "message"` | Сгенерировать новую миграцию |

`setup.py` автоматически читает зависимости из requirements.txt и requirements-test.txt, 
поэтому дублировать их вручную не нужно.

---

## API

### Документация

| URL | Описание |
|---|---|
| http://localhost:8000/docs | Swagger UI |
| http://localhost:8000/redoc | ReDoc |
| http://localhost:8000/health | Health check |

### Эндпоинты

#### Подразделения

| Метод | Путь | Описание |
|---|---|---|
| `POST` | `/departments/` | Создать подразделение |
| `GET` | `/departments/{id}` | Получить подразделение + сотрудники + поддерево |
| `PATCH` | `/departments/{id}` | Переименовать / переместить |
| `DELETE` | `/departments/{id}` | Удалить (cascade или reassign) |

#### Сотрудники

| Метод | Путь | Описание |
|---|---|---|
| `POST` | `/departments/{id}/employees/` | Добавить сотрудника в подразделение |

### Параметры GET /departments/{id}

| Параметр | Тип | По умолчанию | Описание |
|---|---|---|---|
| `depth` | int (0–5) | `1` | Глубина вложенных подразделений |
| `include_employees` | bool | `true` | Включать список сотрудников |
| `sort_employees_by` | `created_at` / `full_name` | `created_at` | Сортировка сотрудников |

### Параметры DELETE /departments/{id}

| Параметр | Обязателен | Описание |
|---|---|---|
| `mode` | да | `cascade` - удалить всё дерево, `reassign` - перевести сотрудников |
| `reassign_to_department_id` | при `mode=reassign` | ID подразделения для перевода сотрудников |

---

## Бизнес-логика

- Нельзя создать сотрудника в несуществующем подразделении - `404`
- Названия подразделений уникальны в пределах одного родителя - `409`
- Нельзя сделать подразделение родителем самого себя - `409`
- Нельзя создать цикл при перемещении подразделения - `409`
- Имена обрезаются по краям (trim), пустые не принимаются - `422`
- Каскадное удаление работает на уровне БД (FK `ondelete=CASCADE`)

---

## Тесты

```bash
# Локально
pytest -v

# Через Docker
docker compose --profile test run --rm test
```

Отчёты сохраняются в:
- `logs/pytest.log` - полный лог
- `logs/report.html` - HTML отчёт (открыть в браузере)

---

## Логи

Логи пишутся автоматически в папку `logs/` (создаётся при запуске):

| Файл | Содержимое |
|---|---|
| `logs/app.log` | Весь лог приложения (DEBUG и выше) |
| `logs/errors.log` | Только ошибки (ERROR и выше) |
| `logs/pytest.log` | Лог тестов |
