import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, Task, TaskStatus
from app.services import TaskService


@pytest.fixture
def test_db():
    """Create in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return TestingSessionLocal


class TestTaskService:
    """Unit tests for TaskService database operations."""

    def test_create_task(self, test_db):
        """Test creating a new task."""
        db = test_db()
        
        task = TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        assert task.id == "task_001"
        assert task.dataset_id == "ds_001"
        assert task.status == TaskStatus.PENDING
        assert task.result is None
        assert task.error is None
        assert task.created_at is not None

    def test_get_task(self, test_db):
        """Test retrieving a task."""
        db = test_db()
        
        # Create task
        created_task = TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        # Retrieve task
        retrieved_task = TaskService.get_task("task_001", db=db)
        
        assert retrieved_task.id == created_task.id
        assert retrieved_task.dataset_id == created_task.dataset_id

    def test_get_nonexistent_task_returns_none(self, test_db):
        """Test that getting non-existent task returns None."""
        db = test_db()
        
        task = TaskService.get_task("nonexistent", db=db)
        assert task is None

    def test_update_status_to_processing(self, test_db):
        """Test updating task status to PROCESSING."""
        db = test_db()
        
        TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        updated_task = TaskService.update_status(
            "task_001",
            TaskStatus.PROCESSING,
            db=db
        )
        
        assert updated_task.status == TaskStatus.PROCESSING

    def test_update_status_to_completed_with_result(self, test_db):
        """Test updating task to COMPLETED with result."""
        db = test_db()
        
        TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        result = {
            "dataset_id": "ds_001",
            "record_count": 100,
            "category_summary": {"A": 50, "B": 50},
            "average_value": 25.5,
            "invalid_records": 0
        }
        
        updated_task = TaskService.update_status(
            "task_001",
            TaskStatus.COMPLETED,
            result=result,
            db=db
        )
        
        assert updated_task.status == TaskStatus.COMPLETED
        assert updated_task.result is not None
        import json
        assert json.loads(updated_task.result) == result

    def test_update_status_to_failed_with_error(self, test_db):
        """Test updating task to FAILED with error message."""
        db = test_db()
        
        TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        error_msg = "File not found"
        
        updated_task = TaskService.update_status(
            "task_001",
            TaskStatus.FAILED,
            error=error_msg,
            db=db
        )
        
        assert updated_task.status == TaskStatus.FAILED
        assert updated_task.error == error_msg

    def test_update_nonexistent_task_returns_none(self, test_db):
        """Test that updating non-existent task returns None."""
        db = test_db()
        
        result = TaskService.update_status(
            "nonexistent",
            TaskStatus.PROCESSING,
            db=db
        )
        
        assert result is None

    def test_list_tasks_empty(self, test_db):
        """Test listing tasks when database is empty."""
        db = test_db()
        
        tasks = TaskService.list_tasks(db=db)
        assert tasks == []

    def test_list_tasks_ordered_by_creation_time(self, test_db):
        """Test that tasks are ordered by creation time (newest first)."""
        db = test_db()
        
        # Create multiple tasks
        for i in range(3):
            TaskService.create_task(
                task_id=f"task_{i:03d}",
                dataset_id=f"ds_{i:03d}",
                file_path=f"/storage/task_{i:03d}/input.json",
                db=db
            )
        
        tasks = TaskService.list_tasks(db=db)
        
        assert len(tasks) == 3
        # Newest first
        assert tasks[0].id == "task_002"
        assert tasks[1].id == "task_001"
        assert tasks[2].id == "task_000"

    def test_task_status_transitions(self, test_db):
        """Test complete task lifecycle: PENDING → PROCESSING → COMPLETED."""
        db = test_db()
        
        # Create task (PENDING)
        task = TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        assert task.status == TaskStatus.PENDING
        
        # Update to PROCESSING
        task = TaskService.update_status("task_001", TaskStatus.PROCESSING, db=db)
        assert task.status == TaskStatus.PROCESSING
        
        # Update to COMPLETED
        result = {"record_count": 100, "invalid_records": 0}
        task = TaskService.update_status(
            "task_001",
            TaskStatus.COMPLETED,
            result=result,
            db=db
        )
        assert task.status == TaskStatus.COMPLETED

    def test_multiple_tasks_independent(self, test_db):
        """Test that multiple tasks are independent."""
        db = test_db()
        
        # Create two tasks
        task1 = TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        task2 = TaskService.create_task(
            task_id="task_002",
            dataset_id="ds_002",
            file_path="/storage/task_002/input.json",
            db=db
        )
        
        # Update task1 to COMPLETED
        TaskService.update_status(
            "task_001",
            TaskStatus.COMPLETED,
            result={"record_count": 100},
            db=db
        )
        
        # task2 should still be PENDING
        task2_current = TaskService.get_task("task_002", db=db)
        assert task2_current.status == TaskStatus.PENDING

    def test_updated_at_timestamp(self, test_db):
        """Test that updated_at is set when task is updated (not on creation)."""
        db = test_db()
        
        task = TaskService.create_task(
            task_id="task_001",
            dataset_id="ds_001",
            file_path="/storage/task_001/input.json",
            db=db
        )
        
        # updated_at may or may not be None on creation, depending on DB defaults
        initial_updated_at = task.updated_at
        
        # Force a delay to ensure time difference
        import time
        time.sleep(0.1)
        
        # Update status
        updated_task = TaskService.update_status(
            "task_001",
            TaskStatus.PROCESSING,
            db=db
        )
        
        # updated_at should change after update
        assert updated_task.updated_at is not None
        if initial_updated_at is not None:
            assert updated_task.updated_at >= initial_updated_at
