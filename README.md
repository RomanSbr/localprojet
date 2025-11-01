# Cloud AI Dev Assistant — ИИ-помощник разработчика

Собранный под вас Codex-подобный ассистент разработки, который подключается к Timeweb Cloud AI, ходит в GitHub, редактирует репозитории и пушит изменения. Проект состоит из FastAPI-бэкенда, Vue 3 интерфейса и инфраструктуры на Docker Compose.

## Возможности
- Общение с вашим ИИ-агентом через OpenAI-совместимый API с сохранением контекста по сессиям.
- Локальные рабочие копии GitHub-репозиториев с чтением, редактированием, коммитами и пушем.
- WebSocket трансляция ответов и событий в реальном времени.
- UI уровня lead-разработчика: чат, проводник по репозиторию, управление коммитами.
- Постоянное хранение сессий, переписки и задач в Postgres + SQLModel + Alembic.
- Tool-call pipeline с job runner: запуск тестов/сборок по команде агента, логи и статусы в UI.
- Продвинутый браузер репозитория: дерево файлов, Monaco-редактор, diff и очередь задач.
- Интеграция с GitHub OAuth: авторизация, выбор репозитория и ветки прямо из интерфейса.
- Готовая CI/CD сборка (GitHub Actions) и контейнеры для развёртывания.

## Быстрый старт
```bash
# 1. Установите зависимости
./scripts/bootstrap.sh

# 2. Заполните .env на основе .env.example
cp .env.example .env
# впишите TIMEWEB_AGENT_ACCESS_ID и GITHUB_PAT

# 3. Примените миграции (локально)
cd backend
poetry run alembic upgrade head

# 4. Запустите сервисы в Docker
cd infra && docker compose up --build
# backend -> http://localhost:8000/api/docs
# frontend -> http://localhost:5173
```

### Локальная разработка без Docker
```bash
# Backend
source venv/bin/activate
cd backend
poetry run uvicorn app.main:app --reload

# Frontend
cd ../frontend
npm run dev -- --host
```

## Структура
```
backend/            # FastAPI + агент + GitHub сервисы
frontend/           # Vue 3 + Vite SPA для чатика
infra/docker        # Dockerfile'ы и nginx-конфиг
docs/               # Архитектура и план внедрения
scripts/            # Bootstrap и dev-скрипты
.github/workflows   # CI pipeline
```

## Конфигурация
- `TIMEWEB_AGENT_ACCESS_ID` — обязательный идентификатор агента.
- `TIMEWEB_AGENT_BASE_URL` — базовый URL API (по умолчанию указан ваш).
- `TIMEWEB_AGENT_TOKEN` — если включена аутентификация агента.
- `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` — параметры OAuth-приложения GitHub.
- `GITHUB_OAUTH_CALLBACK_URL` — колбэк, зарегистрированный в GitHub (по умолчанию `http://localhost:8000/api/github/oauth/callback`).
- `GITHUB_STATE_SECRET` — секрет для подписи OAuth state.
- `GITHUB_PAT` — опционально: системный PAT для фоновых операций (не обязателен при пользовательской авторизации).
- `WORKSPACE_ROOT` — директория для локальных checkout'ов (`app_data/workspaces`).

## Что ещё сделано
- **Бэкенд**: SQLModel + Alembic, хранение сессий/сообщений/задач, GitHub-оркестрация, event bus, tool-call исполнение и job runner с логами.
- **Фронтенд**: Pinia-store, чат с Markdown, дерево репозитория, Monaco-редактор, diff-панель, очередь задач, unit-тесты (Vitest + Testing Library).
- **Инфраструктура**: Docker Compose (backend, frontend, worker, postgres, redis), CI пайплайн, bootstrap-скрипты, `.env.example`.

## Дальнейшие шаги
1. Автоматизировать генерацию PR/описаний и связывание с задачами (Jira, Linear).
2. Добавить полноценное управление staging/stash ветками и возможность частичного отката изменений из UI.
3. Настроить аутентификацию (JWT + frontend login) и разграничение прав между пользователями.
4. Обогатить журнал действий: аудит tool-call, вложенные файлы, метрики производительности.
5. Подключить интеграционные и e2e-тесты, а также алерты на статус job runner.

## Полезные ссылки
- [Архитектура](docs/architecture.md)
- [План внедрения](docs/implementation-plan.md)
