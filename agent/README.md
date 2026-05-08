# Sollarix Log Agent

Python-скрипт для слежки за лог-файлом Minecraft и отправки событий на бэкенд.

## Что делает

- 👁️ Следит за `latest.log` (watchdog — без polling)
- 🔍 Парсит три типа событий: убийство босса, сообщения чата, прохождение катакомб
- 📡 Отправляет события на VPS бэкенд по HTTP + API Key
- 🔄 Повторяет при ошибке (экспоненциальный backoff)
- 💾 Буферизует события при недоступности бэкенда (до 1000 штук)
- 🔃 Переподключается при ротации лог-файла

## Структура

```
agent/
├── agent/
│   ├── main.py           # Точка входа
│   ├── config.py         # Загрузка config.yaml
│   ├── parser.py         # Регулярки для парсинга строк
│   ├── watcher.py        # watchdog + asyncio
│   ├── sender.py         # HTTP клиент с retry и буфером
│   └── logging_setup.py  # Цветное логирование
├── tests/
│   └── test_parser.py    # Unit-тесты парсера
├── config.example.yaml
└── pyproject.toml
```

## Установка и запуск

```bash
# 1. Перейди в папку агента
cd agent

# 2. Создать venv
python -m venv .venv
.venv\Scripts\activate  # Windows

# 3. Установить зависимости
pip install -e ".[dev]"

# 4. Скопировать конфиг
copy config.example.yaml config.yaml
# Отредактировать config.yaml — указать путь к latest.log, URL бэкенда, API key

# 5. Запустить
python -m agent.main
# или
sollarix-agent

# Запуск с нестандартным конфигом
sollarix-agent path/to/config.yaml
```

## Запуск тестов

```bash
pytest tests/ -v
```

## Конфигурация (`config.yaml`)

| Параметр | Описание |
|---|---|
| `log_path` | Полный путь к `latest.log` |
| `backend_url` | URL бэкенда (например `http://1.2.3.4:8000`) |
| `api_key` | API ключ (совпадает с `AGENT_API_KEY` в `.env` бэкенда) |
| `send.timeout` | Таймаут HTTP запроса (сек) |
| `send.retries` | Кол-во повторов при ошибке |
| `send.retry_delay` | Начальная задержка между повторами (сек) |
| `send.buffer_size` | Макс. кол-во событий в буфере при недоступности бэкенда |
| `logging.level` | Уровень логов (DEBUG/INFO/WARNING/ERROR) |
| `logging.file` | Файл для записи логов (null = только консоль) |
