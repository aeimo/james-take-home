#!/usr/bin/env python
"""
Initialize database tables.
Run this script once before starting the application.
"""

from app.database import init_db

if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("✓ Database initialized successfully!")
