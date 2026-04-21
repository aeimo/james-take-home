import pytest
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

from app.storage import FileStorage
from app.config import STORAGE_DIR


class TestFileStorage:
    """Unit tests for FileStorage file I/O."""

    def test_save_and_load_file(self):
        """Test saving and loading a JSON file."""
        task_id = "test_task_001"
        test_data = {
            "dataset_id": "ds_001",
            "records": [
                {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"}
            ]
        }
        
        content = json.dumps(test_data).encode()
        
        # Save
        file_path = FileStorage.save_file(task_id, content)
        assert Path(file_path).exists()
        
        # Load
        loaded_data = FileStorage.load_file(task_id)
        assert loaded_data == test_data

    def test_save_file_creates_directory(self):
        """Test that save_file creates task directory."""
        task_id = "test_task_dir_creation"
        content = b'{"dataset_id": "ds_001", "records": []}'
        
        file_path = FileStorage.save_file(task_id, content)
        
        assert (STORAGE_DIR / task_id).exists()
        assert (STORAGE_DIR / task_id / "input.json").exists()

    def test_save_invalid_json_raises_error(self):
        """Test that saving invalid JSON raises ValueError."""
        task_id = "test_invalid_json"
        content = b'{invalid json}'
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            FileStorage.save_file(task_id, content)

    def test_load_nonexistent_file_raises_error(self):
        """Test that loading non-existent file raises FileNotFoundError."""
        task_id = "nonexistent_task"
        
        with pytest.raises(FileNotFoundError):
            FileStorage.load_file(task_id)

    def test_uuid_based_paths_prevent_collisions(self):
        """Test that UUID-based paths prevent file collisions."""
        task_id_1 = "550e8400-e29b-41d4-a716-446655440000"
        task_id_2 = "550e8400-e29b-41d4-a716-446655440001"
        
        data_1 = b'{"dataset_id": "ds_001", "records": []}'
        data_2 = b'{"dataset_id": "ds_002", "records": []}'
        
        path_1 = FileStorage.save_file(task_id_1, data_1)
        path_2 = FileStorage.save_file(task_id_2, data_2)
        
        # Paths should be different
        assert path_1 != path_2
        
        # Each should have separate directory
        assert task_id_1 in path_1
        assert task_id_2 in path_2
        
        # Loading should return correct data
        loaded_1 = FileStorage.load_file(task_id_1)
        loaded_2 = FileStorage.load_file(task_id_2)
        
        assert loaded_1 != loaded_2

    def test_save_large_json_file(self):
        """Test saving and loading large JSON files."""
        task_id = "test_large_file"
        large_data = {
            "dataset_id": "ds_large",
            "records": [
                {"id": f"r{i}", "timestamp": "2026-01-01T10:00:00Z", "value": i, "category": "A"}
                for i in range(10000)
            ]
        }
        
        content = json.dumps(large_data).encode()
        path = FileStorage.save_file(task_id, content)
        loaded = FileStorage.load_file(task_id)
        
        assert len(loaded["records"]) == 10000

    def test_save_empty_json_object(self):
        """Test saving minimal valid JSON."""
        task_id = "test_empty_object"
        content = b'{}'
        
        path = FileStorage.save_file(task_id, content)
        loaded = FileStorage.load_file(task_id)
        
        assert loaded == {}

    def test_load_returns_parsed_json(self):
        """Test that load_file returns parsed JSON dict."""
        task_id = "test_json_parsing"
        test_data = {
            "dataset_id": "ds_001",
            "records": [],
            "metadata": {"version": 1.0, "nested": {"key": "value"}}
        }
        
        content = json.dumps(test_data).encode()
        FileStorage.save_file(task_id, content)
        loaded = FileStorage.load_file(task_id)
        
        assert isinstance(loaded, dict)
        assert loaded["metadata"]["nested"]["key"] == "value"

    def test_cleanup_is_callable(self):
        """Test that cleanup method exists and is callable."""
        task_id = "test_cleanup"
        FileStorage.cleanup(task_id)  # Should not raise
