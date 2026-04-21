from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any, Union, List


class Record(BaseModel):
    """Single record in the dataset."""

    id: str
    timestamp: str
    value: Union[float, int]
    category: str


class DatasetInput(BaseModel):
    """Input dataset JSON schema."""

    dataset_id: str
    records: List[Record]


class ProcessingResult(BaseModel):
    """Result of processing a dataset."""

    dataset_id: str
    record_count: int
    category_summary: Dict[str, int]
    average_value: float
    invalid_records: int


class TaskResponse(BaseModel):
    """API response for a task."""

    task_id: str
    dataset_id: str
    status: str
    result: Optional[ProcessingResult] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UploadResponse(BaseModel):
    """Response when file is uploaded."""

    task_id: str
    dataset_id: str
    status: str
    message: str
