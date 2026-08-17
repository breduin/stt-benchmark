# STT Benchmark

Сравнение качества расшифровки аудио у STT-сервисов: Yandex SpeechKit, Шопот, Nexara, Palatine и модели RouterAI. Пользователь подключает свои API-ключи, загружает файл, получает тексты рядом и ставит оценки 1–10. Публичный рейтинг на главной — без имён файлов.

Стек: Django 5.2 + DRF + Celery + Redis + PostgreSQL (Docker Compose), фронт — SolidJS.

## Деплой

Нужны Docker и Node.js (для фронта).

```bash
cp backend/.env.example backend/.env
```

В `backend/.env` задать `DJANGO_SECRET_KEY`, `FERNET_KEY` (Fernet: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`), пароли БД и суперпользователя, `WEB_PORT`.

```bash
cd backend && make run
cd ../frontend && make dev
```

При старте `web`: migrate, collectstatic, суперпользователь из `DJANGO_SUPERUSER_EMAIL` / `DJANGO_SUPERUSER_PASSWORD`.

- API: `http://localhost:$WEB_PORT` (по умолчанию 8000)
- UI: `http://localhost:5173`
- Админка: `/admin/`

Прод-сборка фронта: `cd frontend && make build`.

## Команды

Из `backend/`:

| Команда | Действие |
|---|---|
| `make run` | поднять compose (db, redis, web, celery) |
| `make stop` | остановить |
| `make rerun` | пересобрать и поднять заново |
| `make logs` | логи всех сервисов |
| `make migrate` | миграции в контейнере `web` |
| `make test` | pytest в контейнере `web` |

Из `frontend/`:

| Команда | Действие |
|---|---|
| `make dev` | Vite dev-сервер |
| `make build` | прод-сборка |
