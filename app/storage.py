"""File storage module for handling dataset uploads and retrieval."""

import json
from pathlib import Path
from app.config import STORAGE_DIR


class FileStorage:
    """Handles file I/O operations for uploaded datasets."""

    @staticmethod
    def save_file(task_id: str, content: bytes) -> str:
        """
        Save uploaded file content to storage.

        Validates JSON format, creates task directory, and saves input.json file.

        Args:
            task_id: Unique task identifier (UUID)
            content: Raw file content as bytes

        Returns:
            str: Full path to saved file

        Raises:
            ValueError: If content is not valid JSON
        """
        # Validate JSON format
        try:
            json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {str(e)}")

        # Create task directory
        task_dir = STORAGE_DIR / task_id
        task_dir.mkdir(parents=True, exist_ok=True)

        # Save file
        file_path = task_dir / "input.json"
        file_path.write_bytes(content)

        return str(file_path)

    @staticmethod
    def load_file(task_id: str) -> dict:
        """
        Load a saved JSON file from storage.

        Args:
            task_id: Unique task identifier

        Returns:
            dict: Parsed JSON data

        Raises:
            FileNotFoundError: If task or input.json file doesn't exist
        """
        file_path = STORAGE_DIR / task_id / "input.json"

        if not file_path.exists():
            raise FileNotFoundError(f"File for task {task_id} not found at {file_path}")

        with open(file_path, "r") as f:
            return json.load(f)

    @staticmethod
    def cleanup(task_id: str) -> None:
        """
        Clean up storage directory for a completed task.

        Removes the task directory and all its contents.

        Args:
            task_id: Unique task identifier
        """
        import shutil

        task_dir = STORAGE_DIR / task_id
        if task_dir.exists():
            shutil.rmtree(task_dir)
