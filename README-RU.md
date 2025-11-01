# StartApp - AI-ассистент для разработки

Проект представляет собой веб-приложение с AI-ассистентом для помощи в разработке программного обеспечения.

## Архитектура

Проект состоит из следующих компонентов:

- **Frontend**: Vue 3 + TypeScript приложение
- **Backend**: FastAPI + SQLModel + PostgreSQL
- **Worker**: RQ (Redis Queue) для фоновых задач
- **Database**: PostgreSQL для хранения данных
- **Cache**: Redis для кэширования и очередей
- **Proxy**: Nginx для маршрутизации

## Быстрый старт

### Предварительные требования

- Docker и Docker Compose
- Git

### Запуск проекта

1. **Клонируйте репозиторий**:
   ```bash
   git clone <repository-url>
   cd startapp
   ```

2. **Создайте файл окружения**:
   ```bash
   cp .env.example .env
   ```
   Отредактируйте `.env` при необходимости.

3. **Запустите проект**:
   ```bash
   cd infra && docker compose up --build
   ```

4. **Откройте приложение**:
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API документация: http://localhost:8000/docs

### Команды для разработки

#### Полный запуск всех сервисов
```bash
cd infra && docker compose up --build
```

#### Запуск только базы данных и Redis
```bash
cd infra && docker compose up postgres redis
```

#### Запуск только бэкенда
```bash
cd infra && docker compose up --build backend
```

#### Запуск только фронтенда
```bash
cd infra && docker compose up --build frontend
```

#### Запуск только воркера
```bash
cd infra && docker compose up --build worker
```

#### Остановка всех сервисов
```bash
cd infra && docker compose down
```

#### Остановка с удалением томов
```bash
cd infra && docker compose down -v
```

#### Пересборка с очисткой кэша
```bash
cd infra && docker compose build --no-cache
cd infra && docker compose up
```

#### Просмотр логов
```bash
# Все сервисы
cd infra && docker compose logs -f

# Конкретный сервис
cd infra && docker compose logs -f backend
cd infra && docker compose logs -f frontend
cd infra && docker compose logs -f worker
```

### Миграции базы данных

Миграции выполняются автоматически при запуске бэкенда через Alembic.

#### Ручное выполнение миграций
```bash
cd infra && docker compose exec backend alembic upgrade head
```

#### Создание новой миграции
```bash
cd infra && docker compose exec backend alembic revision --autogenerate -m "Описание изменений"
```

### Переменные окружения

Основные переменные в файле `.env`:

- `POSTGRES_HOST` - хост PostgreSQL
- `POSTGRES_PORT` - порт PostgreSQL
- `POSTGRES_DB` - имя базы данных
- `POSTGRES_USER` - пользователь PostgreSQL
- `POSTGRES_PASSWORD` - пароль PostgreSQL
- `REDIS_URL` - URL Redis
- `BACKEND_HOST` - хост бэкенда
- `BACKEND_PORT` - порт бэкенда
- `FRONTEND_HOST` - хост фронтенда
- `FRONTEND_PORT` - порт фронтенда

## Структура проекта

```
startapp/
├── backend/              # FastAPI бэкенд
│   ├── app/             # Основное приложение
│   ├── tests/           # Тесты
│   └── alembic/         # Миграции базы данных
├── frontend/            # Vue 3 фронтенд
│   ├── src/             # Исходный код
│   └── public/          # Статические файлы
├── infra/               # Docker конфигурация
│   └── docker/          # Dockerfile'ы
├── scripts/             # Вспомогательные скрипты
└── docs/               # Документация
```

## API Endpoints

Основные эндпоинты бэкенда:

- `GET /api/health` - проверка здоровья
- `GET /api/config` - конфигурация
- `GET /api/sessions` - список сессий чата
- `POST /api/sessions` - создание сессии
- `GET /api/sessions/{id}` - получение сессии
- `POST /api/chat` - отправка сообщения
- `GET /api/github/repos` - список репозиториев GitHub
- `WS /api/ws` - WebSocket для реального времени

## Разработка

### Локальная разработка

Для локальной разработки можно запускать сервисы отдельно:

#### Бэкенд
```bash
cd backend
poetry install
poetry run python -m app
```

#### Фронтенд
```bash
cd frontend
npm install
npm run dev
```

### Тестирование

#### Бэкенд тесты
```bash
cd backend
poetry run pytest
```

#### Фронтенд тесты
```bash
cd frontend
npm test
```

## Мониторинг

- **RQ Dashboard**: http://localhost:9181 (если включен)
- **PostgreSQL**: доступ через порт 5432
- **Redis**: доступ через порт 6379

## Устранение неполадок

### Проблемы с подключением к базе данных

1. Проверьте, что PostgreSQL запущен:
   ```bash
   cd infra && docker compose ps postgres
   ```

2. Проверьте логи PostgreSQL:
   ```bash
   cd infra && docker compose logs postgres
   ```

### Проблемы с Redis

1. Проверьте подключение к Redis:
   ```bash
   cd infra && docker compose exec redis redis-cli ping
   ```

### Проблемы с миграциями

1. Принудительно выполните миграции:
   ```bash
   cd infra && docker compose exec backend alembic upgrade head
   ```

### Очистка кэша Docker

Если возникают проблемы со сборкой:

```bash
cd infra && docker compose build --no-cache
docker system prune -f
```

## Лицензия

[Указать лицензию проекта]