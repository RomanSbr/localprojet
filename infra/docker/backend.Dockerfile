FROM python:3.11-slim

WORKDIR /srv/app/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    build-essential \
    curl \
 && rm -rf /var/lib/apt/lists/*

COPY backend/pyproject.toml ./pyproject.toml
COPY backend/app/ ./app/
COPY backend/alembic/ ./alembic/
COPY backend/alembic.ini ./

RUN pip install "poetry==1.7.1" && \
    poetry export -f requirements.txt --without-hashes --output requirements.txt && \
    pip install --no-cache-dir -r requirements.txt

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
