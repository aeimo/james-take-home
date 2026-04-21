"""
Pytest configuration and shared fixtures.
"""
import pytest
import os
import shutil
from pathlib import Path

# Set environment to testing
os.environ["ENV"] = "testing"


@pytest.fixture(scope="session", autouse=True)
def cleanup_storage():
    """Clean up storage directory before and after tests."""
    storage_dir = Path(__file__).parent.parent / "storage"
    
    # Clean before tests
    if storage_dir.exists():
        shutil.rmtree(storage_dir)
    storage_dir.mkdir(exist_ok=True)
    
    yield
    
    # Clean after tests
    if storage_dir.exists():
        shutil.rmtree(storage_dir)


@pytest.fixture(scope="function")
def cleanup_db_after():
    """Clean up database file after each test."""
    yield
    db_path = Path(__file__).parent.parent / "app.db"
    if db_path.exists():
        db_path.unlink()

