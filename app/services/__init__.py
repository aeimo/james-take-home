import json
from typing import Optional, List, Dict, Any
from app.database import SessionLocal, Task, TaskStatus


class TaskService:
    """
    Handles all task database operations.
    Single responsibility: persist and retrieve task state.
    """

    @staticmethod
    def create_task(
        task_id: str,
        dataset_id: str,
        file_path: str,
        db=None
    ) -> Task:
        """
        Create a new task with status PENDING.

        Args:
            task_id: Unique task identifier (UUID)
            dataset_id: Dataset identifier from JSON
            file_path: Path to stored file
            db: Database session (optional, creates new if not provided)

        Returns:
            Created Task object
        """
        if db is None:
            db = SessionLocal()
            should_close = True
        else:
            should_close = False

        try:
            task = Task(
                id=task_id,
                dataset_id=dataset_id,
                status=TaskStatus.PENDING,
                file_path=file_path,
                result=None,
                error=None,
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            return task
        finally:
            if should_close:
                db.close()

    @staticmethod
    def update_status(
        task_id: str,
        status: TaskStatus,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        db=None
    ) -> Optional[Task]:
        """
        Update task status and optionally set result or error.

        Args:
            task_id: Task identifier
            status: New status (TaskStatus enum)
            result: Processing result (dict, will be JSON-serialized)
            error: Error message if failed
            db: Database session (optional, creates new if not provided)

        Returns:
            Updated Task object or None if not found
        """
        if db is None:
            db = SessionLocal()
            should_close = True
        else:
            should_close = False

        try:
            task = db.query(Task).filter(Task.id == task_id).first()
            if not task:
                return None

            task.status = status
            if result is not None:
                task.result = json.dumps(result)
            if error is not None:
                task.error = error

            db.commit()
            db.refresh(task)
            return task
        finally:
            if should_close:
                db.close()

    @staticmethod
    def get_task(task_id: str, db=None) -> Optional[Task]:
        """
        Retrieve a task by ID.

        Args:
            task_id: Task identifier
            db: Database session (optional)

        Returns:
            Task object or None if not found
        """
        if db is None:
            db = SessionLocal()
            should_close = True
        else:
            should_close = False

        try:
            return db.query(Task).filter(Task.id == task_id).first()
        finally:
            if should_close:
                db.close()

    @staticmethod
    def list_tasks(db=None) -> List[Task]:
        """
        List all tasks, ordered by creation time (newest first).

        Args:
            db: Database session (optional)

        Returns:
            List of Task objects
        """
        if db is None:
            db = SessionLocal()
            should_close = True
        else:
            should_close = False

        try:
            return db.query(Task).order_by(Task.created_at.desc()).all()
        finally:
            if should_close:
                db.close()
