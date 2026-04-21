# Data Processing Web System

A simple Python web system for uploading JSON datasets, processing them asynchronously, and tracking results.

---

## Overview

Users can upload a dataset, get a `task_id` immediately, and check back later for results. Processing runs in the background (~15 seconds simulated delay), and multiple uploads are handled safely at the same time.

---

## Stack

- FastAPI
- Celery + Redis
- SQLite
- Basic HTML/JS frontend

---

## Setup

### Docker (recommended)

```bash
docker-compose up
```

Open: http://localhost:8000/static/index.html

---

### Local

Requirements: Python 3.11+, Redis

```bash
python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
python init_db.py
```

Run services (separate terminals):

```bash
uvicorn app.main:app --reload
```

```bash
python -m workers.run
```

```bash
redis-server
```

---

## API

### Upload dataset

POST /datasets

Form data:

- `file` (required)
- `dataset_id` (optional)

Response:

```json
{
  "task_id": "...",
  "status": "pending"
}
```

---

### Get all tasks

GET /tasks

---

### Get task

GET /tasks/{task_id}

---

## Input

```json
{
  "dataset_id": "ds_001",
  "records": [
    {
      "id": "r1",
      "timestamp": "2026-01-01T10:00:00Z",
      "value": 10,
      "category": "A"
    }
  ]
}
```

---

## Output

```json
{
  "dataset_id": "ds_001",
  "record_count": 100,
  "category_summary": {
    "A": 42,
    "B": 38
  },
  "average_value": 47.3,
  "invalid_records": 5
}
```

---

## Rules

- record_count includes all records
- category_summary includes only valid records
- average_value uses only valid records
- invalid_records counts malformed entries

---

## Notes

- Upload returns immediately (~500ms)
- Processing runs in background (~15s)
- Each task uses a UUID (no overwrites)
- Tasks persist in DB
- Add more workers to scale

---

## Run Tests

```bash
pytest
```
