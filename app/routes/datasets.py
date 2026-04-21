import json
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.models import UploadResponse, TaskResponse, DatasetInput, ProcessingResult
from app.database import get_db, Task
from app.storage import FileStorage
from app.services import TaskService
from workers.tasks import process_dataset

router = APIRouter()


@router.post("/datasets", response_model=UploadResponse, status_code=202)
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_id: str = Form(default=None),
    db: Session = Depends(get_db),
):
    """
    Upload a dataset JSON file and create a processing task.

    - Validates JSON format
    - Saves file to storage (UUID-based path to prevent collisions)
    - Creates task in database with status PENDING
    - Enqueues task for processing
    - Returns immediately (202 Accepted) without waiting for processing

    Args:
        file: JSON file to upload
        dataset_id: Optional user-provided identifier
        db: Database session

    Returns:
        202 Accepted with task_id and status

    Raises:
        400: Invalid JSON or file
        422: Missing file field or malformed form
    """
    if not file or not file.filename:
        raise HTTPException(status_code=422, detail="File field is required")

    # Read file content
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")

    # Validate JSON format
    try:
        json_data = json.loads(content)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {str(e)}")

    # JSON must be an object, not an array or primitive
    if not isinstance(json_data, dict):
        raise HTTPException(status_code=400, detail="Invalid JSON: root must be an object")

    # Extract dataset_id from JSON or form
    dataset_id_from_file = json_data.get("dataset_id")
    final_dataset_id = dataset_id or dataset_id_from_file or "unknown"

    # Generate unique task ID
    task_id = str(uuid.uuid4())

    # Save file to storage
    try:
        file_path = FileStorage.save_file(task_id, content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Create task in database
    try:
        task = TaskService.create_task(
            task_id=task_id, dataset_id=final_dataset_id, file_path=file_path, db=db
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create task: {str(e)}")

    # Enqueue for processing (fire-and-forget)
    try:
        process_dataset.delay(task_id)
    except Exception as e:
        # Log but don't fail - task is already created
        print(f"Warning: Failed to enqueue task {task_id}: {str(e)}")

    return UploadResponse(
        task_id=task_id,
        dataset_id=final_dataset_id,
        status="pending",
        message="File uploaded successfully. Processing will begin shortly.",
    )


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, db: Session = Depends(get_db)):
    """
    Get status and result of a specific task.

    Args:
        task_id: Task identifier (UUID)
        db: Database session

    Returns:
        TaskResponse with current status and result (if available)

    Raises:
        404: Task not found
    """
    task = TaskService.get_task(task_id, db=db)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    # Parse result if available
    result_obj = None
    if task.result:
        try:
            result_dict = json.loads(task.result)
            result_obj = ProcessingResult(**result_dict)
        except (json.JSONDecodeError, ValueError):
            pass

    return TaskResponse(
        task_id=task.id,
        dataset_id=task.dataset_id,
        status=task.status.value,
        result=result_obj,
        error=task.error,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("/tasks", response_model=list[TaskResponse])
async def list_tasks(db: Session = Depends(get_db)):
    """
    List all submitted tasks with their current status.

    Returns:
        List of TaskResponse objects, ordered by creation time (newest first)
    """
    tasks = TaskService.list_tasks(db=db)

    response = []
    for task in tasks:
        # Parse result if available
        result_obj = None
        if task.result:
            try:
                result_dict = json.loads(task.result)
                result_obj = ProcessingResult(**result_dict)
            except (json.JSONDecodeError, ValueError):
                pass

        response.append(
            TaskResponse(
                task_id=task.id,
                dataset_id=task.dataset_id,
                status=task.status.value,
                result=result_obj,
                error=task.error,
                created_at=task.created_at,
                updated_at=task.updated_at,
            )
        )

    return response
