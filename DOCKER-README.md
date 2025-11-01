# Docker Setup Guide

This guide provides all necessary commands to run the project using Docker.

## Prerequisites

- Docker and Docker Compose installed
- `.env` file created from `.env.example`

## Quick Start

### 1. Full Project Setup (All Services)
```bash
cd infra && docker compose up --build
```

### 2. Start in Background Mode
```bash
cd infra && docker compose up -d --build
```

## Individual Services

### Backend Only
```bash
cd infra && docker compose up --build backend
```

### Frontend Only
```bash
cd infra && docker compose up --build frontend
```

### Databases Only
```bash
cd infra && docker compose up postgres redis
```

## Management Commands

### Stop All Services
```bash
cd infra && docker compose down
```

### Stop and Remove Volumes (Full Cleanup)
```bash
cd infra && docker compose down -v
```

### View Logs
```bash
# All services
cd infra && docker compose logs -f

# Specific service
cd infra && docker compose logs -f backend
cd infra && docker compose logs -f frontend
```

### Check Service Status
```bash
cd infra && docker compose ps
```

## Rebuild Commands

### Full Rebuild with Cache Clean
```bash
cd infra && docker compose build --no-cache
cd infra && docker compose up
```

### Rebuild Specific Service
```bash
cd infra && docker compose build --no-cache backend
cd infra && docker compose up backend
```

### Force Recreate Containers
```bash
cd infra && docker compose up --force-recreate --build
```

## Database Operations

### Run Migrations
```bash
cd infra && docker compose exec backend alembic upgrade head
```

### Create New Migration
```bash
cd infra && docker compose exec backend alembic revision --autogenerate -m "description"
```

### Reset Database (DANGEROUS - deletes all data)
```bash
cd infra && docker compose down -v
cd infra && docker compose up postgres
# Then run migrations again
```

## Access Points

- **Frontend Application**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/docs
- **Health Check**: http://localhost:8000/api/health

## Troubleshooting

### Clear Docker Cache
```bash
# Remove all unused containers, networks, images
docker system prune

# Remove all volumes
docker volume prune

# Remove all images
docker image prune -a
```

### Reset Everything
```bash
cd infra && docker compose down -v --remove-orphans
docker system prune -a --volumes
cd infra && docker compose up --build
```

### Check Service Health
```bash
# Backend health
curl http://localhost:8000/api/health

# Frontend health
curl http://localhost:5173

# Database connection
cd infra && docker compose exec postgres psql -U postgres -d app -c "SELECT 1;"
```

## Development Workflow

1. **Start development environment**:
   ```bash
   cd infra && docker compose up --build
   ```

2. **Make code changes** - files are mounted as volumes, changes are reflected automatically

3. **Rebuild after dependency changes**:
   ```bash
   cd infra && docker compose build --no-cache backend
   cd infra && docker compose up backend
   ```

4. **Stop when done**:
   ```bash
   cd infra && docker compose down
   ```

## Environment Variables

Make sure your `.env` file contains:
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string  
- `TIMEWEB_AGENT_ACCESS_ID` - Timeweb AI agent ID
- `TIMEWEB_BASE_URL` - Timeweb API base URL

## Notes

- The frontend uses nginx as a reverse proxy to the backend
- All services are configured to restart automatically on failure
- Database data persists in Docker volumes
- Logs are available in the `app_data/logs/` directory