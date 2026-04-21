#!/usr/bin/env python
"""
Worker startup script.
Run this to start the Celery worker in the background.
"""

from workers.celery_app import celery_app
from workers import tasks  # Import tasks to register them

if __name__ == "__main__":
    celery_app.worker_main(
        argv=[
            "worker",
            "--loglevel=info",
            "--concurrency=2",
        ]
    )
