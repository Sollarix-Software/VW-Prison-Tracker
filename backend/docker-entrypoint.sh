#!/bin/sh
set -e

echo "⏳ Применяем миграции Alembic..."
alembic upgrade head

echo "🌱 Засеваем боссов..."
python seed_bosses.py

echo "🚀 Запускаем backend..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
