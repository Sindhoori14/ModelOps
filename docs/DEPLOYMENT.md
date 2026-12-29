# ModelOps Deployment Guide

## Local Development
1. Backend: `cd backend && ..\.venv\Scripts\python -m uvicorn app.main:app --reload`
2. Frontend: `cd frontend && npm run dev`
3. Database migrations: `cd backend && alembic upgrade head`

## Docker Compose
```bash
cp .env.example .env
docker compose up --build
```
> **Note:** Docker was not installed on the authoring machine, so `docker compose up --build` is unverified locally.
