import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(exist_ok=True)

# Database configuration
DATABASE_URL = f"sqlite:///{BASE_DIR}/app.db"

# Redis configuration
REDIS_URL = "redis://redis:6379/0"
REDIS_URL_DEV = "redis://localhost:6379/0"

# Celery configuration
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_RESULT_SERIALIZER = "json"

# Processing
PROCESSING_DELAY_SECONDS = 15  # Simulated delay for long-running task
MAX_FILE_SIZE_MB = 10

# API
API_HOST = "0.0.0.0"
API_PORT = 8000

# Environment
ENV = os.getenv("ENV", "development")
DEBUG = ENV == "development"


def get_config():
    """Get configuration dict for application."""
    return {
        "database_url": DATABASE_URL,
        "redis_url": REDIS_URL if ENV == "production" else REDIS_URL_DEV,
        "storage_dir": STORAGE_DIR,
        "debug": DEBUG,
    }
