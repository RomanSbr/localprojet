FROM python:3.11-slim

ENV POETRY_VERSION=1.7.1 \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
 && rm -rf /var/lib/apt/lists/*

RUN pip install "poetry==$POETRY_VERSION"

COPY backend/pyproject.toml backend/poetry.lock* ./
RUN poetry install --no-root --no-dev --no-interaction --no-ansi

COPY backend ./app

CMD ["poetry", "run", "rq", "worker", "--url", "redis://redis:6379/0", "default"]
