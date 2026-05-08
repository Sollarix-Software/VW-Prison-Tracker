# Sollarix Backend

FastAPI-бэкенд для VimeWorld Prison Tracker.

## Структура

```
backend/
├── app/
│   ├── main.py          # FastAPI app, lifespan, CORS
│   ├── config.py        # Настройки (pydantic-settings)
│   ├── database.py      # Async SQLAlchemy engine
│   ├── models.py        # ORM модели
│   ├── schemas.py       # Pydantic схемы
│   ├── dependencies.py  # FastAPI зависимости (auth)
│   ├── redis_client.py  # Redis helpers
│   └── routers/
│       ├── agent.py     # POST /api/agent/event
│       ├── bosses.py    # GET /api/bosses
│       ├── players.py   # GET /api/players/active
│       ├── catacombs.py # GET /api/catacombs/records|types
│       ├── auth.py      # POST /api/auth/login
│       └── websocket.py # WS /api/ws
├── alembic/             # Миграции БД
├── alembic.ini
├── pyproject.toml
└── .env.example
```

## Запуск

```bash
# 1. Создать venv
python -m venv .venv
.venv\Scripts\activate  # Windows

# 2. Установить зависимости
pip install -e .

# 3. Скопировать .env
copy .env.example .env
# отредактировать .env — вписать реальные данные БД и ключи

# 4. Применить миграции (или таблицы создадутся автоматически при DEBUG=true)
alembic upgrade head

# 5. Запустить
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Docs

После запуска: http://localhost:8000/docs
