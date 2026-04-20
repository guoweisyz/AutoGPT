# Ability-Driven Learning MVP (English + Math)

A trial-ready backend for a personalized learning platform focused on Chinese K12 children, driven by **current ability** instead of age.

## What is upgraded for trial release
- Parent auth (register/login + bearer token)
- Protected parent-side endpoints
- Full-stack delivery: built-in frontend page at `/`
- Health endpoint (`/healthz`) for deployment checks
- Environment-driven settings via `.env`
- Dockerfile for quick cloud deployment

## Features
- Ability profile per subject (`L1-L8`)
- Knowledge-point mastery tracking (`0-100`)
- Daily plan generation (50% main, 30% review, 20% challenge)
- Answer submission with mastery updates
- Wrong-book + spaced review scheduling (D1/D3/D7)
- Parent weekly summary endpoint

## Local quickstart
```bash
cd autogpts/learning_mvp
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Docker quickstart
```bash
cd autogpts/learning_mvp
docker build -t learning-mvp .
docker run --rm -p 8000:8000 --env-file .env learning-mvp
```

## Frontend
- Open `http://localhost:8000/` to use the built-in parent dashboard for auth, student setup, assessment, plan fetch, answer submission, review, and weekly report.

## Core API
- `GET  /healthz`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/students` (auth required)
- `POST /api/v1/assessment/start` (auth required)
- `POST /api/v1/assessment/submit` (auth required)
- `GET  /api/v1/learning-plan/today` (auth required)
- `POST /api/v1/practice/submit-answer`
- `GET  /api/v1/review/today`
- `GET  /api/v1/parent/weekly-report` (auth required)

## Run tests
```bash
cd autogpts/learning_mvp
pytest -q
```

This version still uses SQLite by default for speed. For production, use Postgres via `LEARNING_MVP_DATABASE_URL`.
