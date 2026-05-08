FROM python:3.11-slim

WORKDIR /app

# Системные зависимости для asyncpg
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Зависимости Python — отдельным слоем для кэша
COPY pyproject.toml .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir .

# Исходники
COPY app/        ./app/
COPY alembic/    ./alembic/
COPY alembic.ini ./alembic.ini
COPY seed_bosses.py ./seed_bosses.py

EXPOSE 8000

# entrypoint: миграции → seed → запуск сервера
COPY docker-entrypoint.sh ./docker-entrypoint.sh
RUN chmod +x ./docker-entrypoint.sh

ENTRYPOINT ["./docker-entrypoint.sh"]
