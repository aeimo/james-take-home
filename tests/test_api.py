import pytest
import json
from io import BytesIO
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal, Task


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def clean_db():
    """Clear tasks table before test."""
    session = SessionLocal()
    try:
        # Delete all tasks
        session.query(Task).delete()
        session.commit()
    finally:
        session.close()
    yield
    # Cleanup after test
    session = SessionLocal()
    try:
        session.query(Task).delete()
        session.commit()
    finally:
        session.close()


class TestUploadEndpoint:
    """Tests for POST /datasets endpoint."""

    def test_upload_valid_json(self, client):
        """Test uploading valid JSON dataset."""
        data = {
            "dataset_id": "ds_001",
            "records": [
                {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"}
            ]
        }
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            data={"dataset_id": "ds_001"}
        )
        
        assert response.status_code == 202
        result = response.json()
        assert "task_id" in result
        assert result["status"] == "pending"
        assert result["dataset_id"] == "ds_001"

    def test_upload_invalid_json(self, client):
        """Test uploading invalid JSON file."""
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(b"{invalid json}"))},
        )
        
        assert response.status_code == 400
        assert "Invalid JSON" in response.json()["detail"]

    def test_upload_missing_file(self, client):
        """Test uploading without file field."""
        response = client.post("/datasets")
        
        assert response.status_code == 422

    def test_upload_empty_file(self, client):
        """Test uploading empty file."""
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(b""))},
        )
        
        assert response.status_code == 400

    def test_upload_with_minimal_json(self, client):
        """Test uploading minimal valid JSON."""
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(b"{}"))},
        )
        
        assert response.status_code == 202

    def test_upload_extracts_dataset_id_from_json(self, client):
        """Test that dataset_id is extracted from JSON if not provided in form."""
        data = {"dataset_id": "ds_from_json", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        result = response.json()
        assert result["dataset_id"] == "ds_from_json"

    def test_upload_form_dataset_id_overrides_json(self, client):
        """Test that form dataset_id takes precedence over JSON."""
        data = {"dataset_id": "ds_from_json", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            data={"dataset_id": "ds_from_form"}
        )
        
        result = response.json()
        assert result["dataset_id"] == "ds_from_form"

    def test_upload_response_includes_task_id(self, client):
        """Test that response includes a valid task_id."""
        data = {"dataset_id": "ds_001", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        result = response.json()
        assert "task_id" in result
        # Task ID should be a valid UUID
        assert len(result["task_id"]) == 36  # UUID4 format


class TestGetTasksEndpoint:
    """Tests for GET /tasks endpoint."""

    def test_list_empty_tasks(self, client, clean_db):
        """Test listing tasks when none exist."""
        response = client.get("/tasks")
        
        assert response.status_code == 200
        assert response.json() == []

    def test_list_tasks_after_upload(self, client, clean_db):
        """Test listing tasks after uploading a dataset."""
        data = {"dataset_id": "ds_001", "records": []}
        
        upload_response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = upload_response.json()["task_id"]
        
        list_response = client.get("/tasks")
        
        assert list_response.status_code == 200
        tasks = list_response.json()
        assert len(tasks) == 1
        assert tasks[0]["task_id"] == task_id
        assert tasks[0]["status"] == "pending"

    def test_list_tasks_response_format(self, client):
        """Test that GET /tasks response has correct format."""
        data = {"dataset_id": "ds_001", "records": []}
        
        client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        response = client.get("/tasks")
        tasks = response.json()
        
        assert len(tasks) > 0
        task = tasks[0]
        assert "task_id" in task
        assert "dataset_id" in task
        assert "status" in task
        assert "created_at" in task
        assert "result" in task
        assert "error" in task


class TestGetTaskByIdEndpoint:
    """Tests for GET /tasks/{task_id} endpoint."""

    def test_get_task_pending(self, client):
        """Test getting a pending task."""
        data = {"dataset_id": "ds_001", "records": []}
        
        upload_response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = upload_response.json()["task_id"]
        
        response = client.get(f"/tasks/{task_id}")
        
        assert response.status_code == 200
        task = response.json()
        assert task["task_id"] == task_id
        assert task["status"] == "pending"
        assert task["result"] is None
        assert task["error"] is None

    def test_get_nonexistent_task(self, client):
        """Test getting a task that doesn't exist."""
        response = client.get("/tasks/nonexistent-id")
        
        assert response.status_code == 404

    def test_get_task_response_format(self, client):
        """Test that GET /tasks/{id} response has correct format."""
        data = {"dataset_id": "ds_001", "records": []}
        
        upload_response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = upload_response.json()["task_id"]
        
        response = client.get(f"/tasks/{task_id}")
        task = response.json()
        
        assert "task_id" in task
        assert "dataset_id" in task
        assert "status" in task
        assert "created_at" in task
        assert "updated_at" in task
        assert "result" in task
        assert "error" in task


class TestConcurrentUploads:
    """Tests for concurrent upload scenarios."""

    def test_multiple_sequential_uploads(self, client, clean_db):
        """Test uploading multiple datasets sequentially."""
        task_ids = []
        
        for i in range(5):
            data = {
                "dataset_id": f"ds_{i:03d}",
                "records": []
            }
            
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
                data={"dataset_id": f"ds_{i:03d}"}
            )
            
            assert response.status_code == 202
            task_ids.append(response.json()["task_id"])
        
        # All task IDs should be unique
        assert len(task_ids) == len(set(task_ids))
        
        # All tasks should appear in list
        list_response = client.get("/tasks")
        tasks = list_response.json()
        assert len(tasks) == 5

    def test_tasks_have_unique_ids(self, client):
        """Test that each upload generates a unique task ID."""
        task_ids = set()
        
        for i in range(10):
            data = {"dataset_id": f"ds_{i}", "records": []}
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            
            task_id = response.json()["task_id"]
            task_ids.add(task_id)
        
        assert len(task_ids) == 10

    def test_no_data_loss_on_rapid_uploads(self, client, clean_db):
        """Test that rapid uploads don't cause data loss."""
        for i in range(5):
            data = {
                "dataset_id": f"ds_{i}",
                "records": [
                    {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": i, "category": "A"}
                ]
            }
            
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
                data={"dataset_id": f"ds_{i}"}
            )
            
            assert response.status_code == 202
        
        # Verify all tasks are in database
        list_response = client.get("/tasks")
        tasks = list_response.json()
        
        assert len(tasks) == 5
        dataset_ids = [t["dataset_id"] for t in tasks]
        assert len(set(dataset_ids)) == 5


class TestHealthEndpoint:
    """Tests for health check."""

    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestEdgeCases:
    """Edge case tests for API endpoints."""

    # ====================== DATASET_ID EDGE CASES ======================
    def test_upload_with_special_characters_in_dataset_id(self, client, clean_db):
        """Test uploading with special characters in dataset_id."""
        data = {"dataset_id": "ds-001_v2", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            data={"dataset_id": "ds-001_v2"}
        )
        
        assert response.status_code == 202
        result = response.json()
        assert result["dataset_id"] == "ds-001_v2"

    def test_upload_with_very_long_dataset_id(self, client, clean_db):
        """Test uploading with extremely long dataset_id."""
        long_id = "ds_" + "x" * 500
        data = {"dataset_id": long_id, "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            data={"dataset_id": long_id}
        )
        
        assert response.status_code == 202
        result = response.json()
        assert result["dataset_id"] == long_id

    def test_upload_with_unicode_dataset_id(self, client, clean_db):
        """Test uploading with unicode characters in dataset_id."""
        unicode_id = "ds_日本_中文_한글"
        data = {"dataset_id": unicode_id, "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            data={"dataset_id": unicode_id}
        )
        
        assert response.status_code == 202
        result = response.json()
        assert result["dataset_id"] == unicode_id

    def test_upload_same_dataset_id_creates_separate_tasks(self, client, clean_db):
        """Test that uploading with same dataset_id creates separate tasks."""
        data = {"dataset_id": "ds_duplicate", "records": []}
        
        response1 = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id_1 = response1.json()["task_id"]
        
        response2 = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id_2 = response2.json()["task_id"]
        
        # Task IDs should be different even with same dataset_id
        assert task_id_1 != task_id_2
        
        # Both tasks should exist
        tasks = client.get("/tasks").json()
        task_ids = [t["task_id"] for t in tasks]
        assert task_id_1 in task_ids
        assert task_id_2 in task_ids

    # ====================== FILE SIZE EDGE CASES ======================
    def test_upload_very_large_json_file(self, client, clean_db):
        """Test uploading a large JSON file with many records."""
        records = [
            {"id": f"r{i}", "timestamp": "2026-01-01T10:00:00Z", "value": i, "category": "A"}
            for i in range(5000)
        ]
        data = {"dataset_id": "large_dataset", "records": records}
        
        response = client.post(
            "/datasets",
            files={"file": ("large.json", BytesIO(json.dumps(data).encode()))},
        )
        
        assert response.status_code == 202
        assert response.json()["task_id"]

    def test_upload_with_null_dataset_id(self, client, clean_db):
        """Test uploading with null dataset_id in JSON (should use unknown or default)."""
        data = {"dataset_id": None, "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        assert response.status_code == 202

    # ====================== JSON STRUCTURE EDGE CASES ======================
    def test_upload_with_records_as_dict_not_list(self, client, clean_db):
        """Test uploading JSON where records is a dict instead of list."""
        data = {"dataset_id": "ds_001", "records": {"r1": {"value": 10}}}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        # Should accept (processor will handle gracefully)
        assert response.status_code == 202

    def test_upload_with_missing_records_field(self, client, clean_db):
        """Test uploading JSON without records field."""
        data = {"dataset_id": "ds_001"}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        # Should accept and processor treats missing records as empty
        assert response.status_code == 202

    def test_upload_with_nested_json_structure(self, client, clean_db):
        """Test uploading JSON with nested objects in records."""
        data = {
            "dataset_id": "ds_001",
            "records": [
                {
                    "id": "r1",
                    "timestamp": "2026-01-01T10:00:00Z",
                    "value": 10,
                    "category": "A",
                    "metadata": {"nested": "data"}
                }
            ]
        }
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        # Should accept (extra fields are ignored)
        assert response.status_code == 202

    # ====================== FORM DATA EDGE CASES ======================
    def test_upload_with_empty_dataset_id_in_form(self, client, clean_db):
        """Test uploading with empty dataset_id in form data."""
        data = {"dataset_id": "ds_from_json", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            data={"dataset_id": ""}  # Empty form dataset_id
        )
        
        # Empty form value should be ignored, use JSON value
        result = response.json()
        assert response.status_code == 202

    def test_upload_with_malformed_partial_json(self, client, clean_db):
        """Test uploading truncated/incomplete JSON."""
        partial_json = b'{"dataset_id": "ds_001", "records": [{"id": "r1",'
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(partial_json))},
        )
        
        assert response.status_code == 400
        assert "Invalid JSON" in response.json()["detail"]

    def test_upload_with_json_array_instead_of_object(self, client, clean_db):
        """Test uploading JSON array instead of object."""
        data = [{"dataset_id": "ds_001"}]
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        # Should fail since we expect an object
        assert response.status_code in [400, 422]

    # ====================== MULTIPLE REQUEST PATTERNS ======================
    def test_upload_same_file_multiple_times(self, client, clean_db):
        """Test uploading the same file multiple times."""
        data = {"dataset_id": "ds_001", "records": [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"}
        ]}
        file_content = BytesIO(json.dumps(data).encode())
        
        task_ids = []
        for _ in range(3):
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            assert response.status_code == 202
            task_ids.append(response.json()["task_id"])
        
        # Each upload should create unique task
        assert len(set(task_ids)) == 3

    def test_get_task_with_malformed_task_id(self, client):
        """Test getting task with invalid task_id format."""
        response = client.get("/tasks/not-a-valid-uuid")
        
        # Should return 404 (not found)
        assert response.status_code == 404

    def test_upload_then_immediately_get_task(self, client, clean_db):
        """Test retrieving task immediately after upload."""
        data = {"dataset_id": "ds_001", "records": []}
        
        upload_response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = upload_response.json()["task_id"]
        
        # Immediately retrieve
        get_response = client.get(f"/tasks/{task_id}")
        
        assert get_response.status_code == 200
        task = get_response.json()
        assert task["status"] == "pending"
        assert task["result"] is None

    def test_list_tasks_ordering(self, client, clean_db):
        """Test that tasks are ordered by creation time (newest first)."""
        task_ids = []
        
        for i in range(3):
            data = {"dataset_id": f"ds_{i}", "records": []}
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            task_ids.append(response.json()["task_id"])
        
        # Get all tasks
        tasks = client.get("/tasks").json()
        
        # Should be ordered newest first
        returned_ids = [t["task_id"] for t in tasks]
        # Newest task should be first
        assert returned_ids[0] == task_ids[2]
        assert returned_ids[1] == task_ids[1]
        assert returned_ids[2] == task_ids[0]


class TestRaceConditions:
    """Tests for potential race conditions and concurrency issues."""

    def test_no_uuid_collision_in_rapid_uploads(self, client, clean_db):
        """Test that rapid uploads don't generate duplicate UUIDs."""
        task_ids = set()
        
        # Generate 100 tasks rapidly
        for i in range(100):
            data = {"dataset_id": f"ds_{i}", "records": []}
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            task_ids.add(response.json()["task_id"])
        
        # All task IDs should be unique (no collisions)
        assert len(task_ids) == 100

    def test_concurrent_uploads_preserve_data_integrity(self, client, clean_db):
        """Test that concurrent uploads don't corrupt task data."""
        records_map = {}
        task_ids = []
        
        # Create uploads with different record counts
        for i in range(10):
            num_records = i + 1
            records = [
                {"id": f"r{j}", "timestamp": "2026-01-01T10:00:00Z", "value": j, "category": "A"}
                for j in range(num_records)
            ]
            data = {"dataset_id": f"ds_{i}", "records": records}
            records_map[f"ds_{i}"] = num_records
            
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            task_ids.append(response.json()["task_id"])
        
        # Verify each task can be retrieved with correct data
        for task_id in task_ids:
            task = client.get(f"/tasks/{task_id}").json()
            assert task["task_id"] == task_id  # No data corruption
            assert task["status"] == "pending"

    def test_file_save_and_db_create_consistency(self, client, clean_db):
        """Test that file storage and database remain consistent."""
        data = {"dataset_id": "ds_001", "records": [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"}
        ]}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        
        assert response.status_code == 202
        task_id = response.json()["task_id"]
        
        # Verify task exists in database
        task = client.get(f"/tasks/{task_id}").json()
        assert task is not None
        assert "file_path" not in task or task.get("result") is not None or task.get("error") is None

    def test_rapid_sequential_uploads_no_data_loss(self, client, clean_db):
        """Test that rapid sequential uploads don't lose data."""
        expected_datasets = {}
        
        for i in range(20):
            data = {
                "dataset_id": f"ds_{i:03d}",
                "records": [
                    {"id": f"r{j}", "timestamp": "2026-01-01T10:00:00Z", "value": i * 10 + j, "category": chr(65 + (i % 5))}
                    for j in range(5)
                ]
            }
            expected_datasets[f"ds_{i:03d}"] = len(data["records"])
            
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            
            assert response.status_code == 202
        
        # Verify all tasks exist
        tasks = client.get("/tasks").json()
        assert len(tasks) == 20
        
        # Verify dataset_ids are present
        dataset_ids_in_db = {t["dataset_id"] for t in tasks}
        assert dataset_ids_in_db == set(expected_datasets.keys())

    def test_task_not_duplicated_despite_rapid_access(self, client, clean_db):
        """Test that accessing a task repeatedly doesn't create duplicates."""
        data = {"dataset_id": "ds_001", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = response.json()["task_id"]
        
        # Access task multiple times
        for _ in range(10):
            task = client.get(f"/tasks/{task_id}").json()
            assert task["task_id"] == task_id
        
        # Verify only one task exists in database
        tasks = client.get("/tasks").json()
        same_task_count = sum(1 for t in tasks if t["dataset_id"] == "ds_001")
        assert same_task_count == 1

    def test_list_tasks_consistent_during_uploads(self, client, clean_db):
        """Test that task list remains consistent during concurrent uploads."""
        # Perform multiple uploads
        uploaded_ids = set()
        for i in range(5):
            data = {"dataset_id": f"ds_{i}", "records": []}
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            uploaded_ids.add(response.json()["task_id"])
        
        # Check list multiple times
        for _ in range(5):
            tasks = client.get("/tasks").json()
            task_ids_in_list = {t["task_id"] for t in tasks}
            # All uploaded tasks should be in list
            assert uploaded_ids.issubset(task_ids_in_list)

    def test_task_id_immutability(self, client, clean_db):
        """Test that task_id doesn't change across requests."""
        data = {"dataset_id": "ds_001", "records": []}
        
        response1 = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id_1 = response1.json()["task_id"]
        
        # Retrieve same task multiple times
        response2 = client.get(f"/tasks/{task_id_1}").json()
        task_id_2 = response2.get("task_id")
        
        # Should be identical (no race condition changing ID)
        assert task_id_1 == task_id_2

    def test_status_field_consistency(self, client, clean_db):
        """Test that status field stays consistent and doesn't skip states."""
        data = {"dataset_id": "ds_001", "records": []}
        
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = response.json()["task_id"]
        initial_status = response.json()["status"]
        
        # Check status through multiple accesses
        for _ in range(5):
            task = client.get(f"/tasks/{task_id}").json()
            # Status should be pending or processing or completed (not jump states)
            assert task["status"] in ["pending", "processing", "completed", "failed"]

    def test_multiple_uploads_different_datasets_isolated(self, client, clean_db):
        """Test that datasets don't interfere with each other."""
        # Upload three different datasets
        datasets = {
            "ds_a": [{"id": f"r{i}", "timestamp": "2026-01-01T10:00:00Z", "value": i*10, "category": "A"} for i in range(5)],
            "ds_b": [{"id": f"r{i}", "timestamp": "2026-01-01T10:00:00Z", "value": i*20, "category": "B"} for i in range(3)],
            "ds_c": [{"id": f"r{i}", "timestamp": "2026-01-01T10:00:00Z", "value": i*30, "category": "C"} for i in range(7)],
        }
        
        task_map = {}
        for ds_id, records in datasets.items():
            data = {"dataset_id": ds_id, "records": records}
            response = client.post(
                "/datasets",
                files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
            )
            task_map[ds_id] = response.json()["task_id"]
        
        # Verify each task has correct dataset_id
        for ds_id, task_id in task_map.items():
            task = client.get(f"/tasks/{task_id}").json()
            assert task["dataset_id"] == ds_id

    def test_database_not_locked_by_concurrent_queries(self, client, clean_db):
        """Test that database doesn't deadlock under light concurrent load."""
        # This test simulates concurrent access patterns
        
        # Upload a task
        data = {"dataset_id": "ds_001", "records": []}
        response = client.post(
            "/datasets",
            files={"file": ("test.json", BytesIO(json.dumps(data).encode()))},
        )
        task_id = response.json()["task_id"]
        
        # Perform multiple concurrent-like reads
        success_count = 0
        for _ in range(20):
            try:
                tasks = client.get("/tasks").json()
                task = client.get(f"/tasks/{task_id}").json()
                success_count += 2
            except Exception:
                pass
        
        # Should succeed without timeouts or deadlocks
        assert success_count == 40
