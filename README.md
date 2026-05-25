# Marketplace Auto Responder (Production-Quality MVP)

Backend-сервис для автоматических ответов на отзывы Ozon/Wildberries (через mock marketplace adapter).

## Структура проекта

```text
app/
├── main.py
├── config.py
├── db.py
├── models.py
├── schemas.py
├── logger.py
├── api/
│   └── routes.py
├── services/
│   ├── ai.py
│   ├── marketplace.py
│   ├── responder.py
│   ├── validator.py
│   └── scheduler.py
├── repositories/
│   └── reviews.py
├── worker.py
├── prompts/
│   └── review_prompt.txt
requirements.txt
.env.example
README.md
```

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Заполните `OPENAI_API_KEY` в `.env`.

## Переменные окружения

- `APP_NAME`
- `APP_VERSION`
- `LOG_LEVEL`
- `DATABASE_URL`
- `OPENAI_API_KEY`
- `OPENAI_MODEL` (по умолчанию `gpt-5.5`)
- `OPENAI_TEMPERATURE`
- `OPENAI_TIMEOUT_SECONDS`
- `WORKER_POLL_INTERVAL_SECONDS`
- `MAX_REPLY_LENGTH`
- `FALLBACK_REPLY`

## Запуск FastAPI

```bash
uvicorn app.main:app --reload
```

## Запуск Worker

```bash
python -m app.worker
```

## API endpoints

- `GET /` — health check
- `POST /run` — вручную запустить обработку отзывов
- `GET /reviews` — список отзывов
- `GET /reviews/{id}` — детали отзыва

## Примеры запросов

```bash
curl -X GET http://127.0.0.1:8000/
curl -X POST http://127.0.0.1:8000/run
curl -X GET http://127.0.0.1:8000/reviews
curl -X GET http://127.0.0.1:8000/reviews/1
```

## Поведение обработки

1. Получает новые отзывы через marketplace adapter (`MockMarketplaceClient`).
2. Дедупликация по `marketplace_review_id`.
3. Пропускает отзывы не 4–5.
4. Генерирует ответ в AI service.
5. Проверяет guardrails (empty, length, blacklist).
6. Отправляет ответ.
7. Сохраняет результат и статус (`pending`, `processed`, `failed`).

## Self-review архитектуры

### Сильные стороны
- Чёткое разделение слоёв: API / service / repository / infra.
- Явный adapter-подход для marketplace-клиента.
- Structured logging JSON-формата для наблюдаемости.
- Повторно используемая retry-логика и аккуратный error handling.

### Слабые места MVP
- Нет Alembic-миграций.
- Нет тестов (unit/integration).
- Нет outbox/event-driven механизма для гарантированной доставки reply.
- Нет idempotency keys для внешней отправки кроме dedup по review id.

### Что улучшить для production
- Добавить Alembic и migration pipeline.
- Добавить metrics/trace (Prometheus + OpenTelemetry).
- Добавить rate-limit/circuit-breaker для OpenAI и marketplace API.
- Добавить очередь (Celery/RQ/Kafka) вместо бесконечного poll-loop.

### План перехода SQLite → Postgres
1. Добавить `postgresql+psycopg` DSN в `DATABASE_URL`.
2. Подключить Alembic и зафиксировать схему migration-скриптами.
3. Использовать managed Postgres + connection pool tuning.
4. Прогнать data migration и smoke tests.

### Dockerization
- Добавить `Dockerfile` (python:3.11-slim, non-root user, healthcheck).
- Добавить `docker-compose.yml` для API + worker + postgres.
- Прокинуть env через `.env`/secrets.
- Отдельные команды запуска для web и worker контейнеров.
