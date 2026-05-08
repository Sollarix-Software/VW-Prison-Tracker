FROM python:3.11-slim

WORKDIR /srv

# Устанавливаем зависимости отдельным слоем (кэш)
COPY pyproject.toml ./bot/pyproject.toml
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir ./bot

# Копируем исходники бота в /srv/bot/
COPY . ./bot/

# Запускаем как пакет: from bot.config import ... теперь работает
CMD ["python", "-m", "bot.main"]
