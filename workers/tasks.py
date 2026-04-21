import time
from celery import current_task
from workers.celery_app import celery_app
from app.storage import FileStorage
from app.services.dataset_processor import DatasetProcessor
from app.services import TaskService
from app.database import TaskStatus
from app.config import PROCESSING_DELAY_SECONDS


@celery_app.task(bind=True, name="process_dataset")
def process_dataset(self, task_id: str):
    """
    Celery task coordinator for processing a dataset.

    Flow:
    1. Update task status to PROCESSING
    2. Load file from storage
    3. Call DatasetProcessor to compute results
    4. Update task to COMPLETED with result
    5. On error, mark task as FAILED

    Args:
        task_id: Unique task identifier
    """
    try:
        # Update task status to PROCESSING
        TaskService.update_status(task_id, TaskStatus.PROCESSING)

        # Load dataset from file
        dataset_dict = FileStorage.load_file(task_id)

        # Extract required fields
        dataset_id = dataset_dict.get("dataset_id", "unknown")
        records = dataset_dict.get("records", [])

        # Simulate long-running computation
        time.sleep(PROCESSING_DELAY_SECONDS)

        # Process dataset
        result = DatasetProcessor.process(dataset_id, records)

        # Save result to database
        TaskService.update_status(
            task_id,
            TaskStatus.COMPLETED,
            result=result
        )

        return {
            "status": "success",
            "task_id": task_id,
            "result": result
        }

    except FileNotFoundError as e:
        error_msg = f"File not found: {str(e)}"
        TaskService.update_status(task_id, TaskStatus.FAILED, error=error_msg)
        raise self.retry(exc=e, countdown=2, max_retries=3)

    except ValueError as e:
        error_msg = f"Invalid data: {str(e)}"
        TaskService.update_status(task_id, TaskStatus.FAILED, error=error_msg)
        return {"status": "failed", "error": error_msg}

    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        TaskService.update_status(task_id, TaskStatus.FAILED, error=error_msg)
        raise self.retry(exc=e, countdown=2, max_retries=3)
