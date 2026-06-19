# Event Processor

Микросервис для обработки и передачи данных о кликах и покупках в аналитическую систему AdVantage.

Принимает S2S-запросы от **ADs Service** (клики) и **Payment Service** (покупки), матчит их по `clid` и отправляет объединённые данные в AdVantage.

## Стек

- **FastAPI** — HTTP API
- **SQLAlchemy** + **asyncpg** — асинхронная работа с БД
- **PostgreSQL** — хранение кликов, покупок и очереди отправки
- **APScheduler** — фоновые воркеры
- **Alembic** — миграции
- **Docker / Docker Compose** — окружение

## Архитектура

Два фоновых воркера:

- **Matcher** (каждые 5 сек) — ищет покупки без пары и матчит их с кликами по `clid`. При нахождении пары создаёт запись в очереди отправки.
- **Sender** (каждые 10 сек) — берёт неотправленные записи из очереди и передаёт в AdVantage. При неуспешной отправке запись остаётся в очереди и будет повторена.

## Правила обработки

- **Клики** — дедупликация по `clid`, повторные клики игнорируются.
- **Покупки** — дедупликация по паре `clid + ts`, один пользователь может совершить несколько покупок.
- **Задержка данных** — если покупка пришла раньше клика, она остаётся в БД и будет обработана матчером когда придёт клик.

## Запуск

1. Создать `.env` на основе `.env.example` и заполнить значения:

```env
DB_HOST=db
DB_PORT=5432
DB_USER=postgres
DB_PASS=your_password
DB_NAME=event_processor
ADVANTAGE_URL=https://my.advantage.com/api/v3/click/
ADVANTAGE_TOKEN=your_token
API_BASE_URL=http://localhost:8000
```

2. Запустить контейнеры:

```bash
docker compose up --build
```

3. Накатить миграции:

```bash
docker compose exec app alembic upgrade head
```

Приложение доступно на `http://localhost:8000`.

Документация API — `http://localhost:8000/docs`.

## Эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/api/clicks/` | Приём клика от ADs Service |
| POST | `/api/payments/` | Приём покупки от Payment Service |

## Тесты

```bash
pytest tests/ -v
```
