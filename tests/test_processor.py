import pytest
from app.services.dataset_processor import DatasetProcessor


class TestDatasetProcessor:
    """Unit tests for DatasetProcessor business logic."""

    def test_process_valid_records(self):
        """Test processing dataset with all valid records."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "B"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["dataset_id"] == "ds_001"
        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        assert result["average_value"] == 20.0
        assert result["category_summary"] == {"A": 2, "B": 1}

    def test_process_mixed_valid_invalid(self):
        """Test processing dataset with both valid and invalid records."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "invalid", "value": 20, "category": "B"},  # Invalid timestamp
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A"},
            {
                "id": "r4",
                "timestamp": "2026-01-01T10:03:00Z",
                "value": "not_a_number",
                "category": "A",
            },  # Invalid value
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 4
        assert result["invalid_records"] == 2
        assert result["average_value"] == 20.0  # (10 + 30) / 2
        assert result["category_summary"] == {"A": 2}

    def test_process_missing_fields(self):
        """Test that records with missing fields are marked invalid."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10},  # Missing category
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "category": "B"},  # Missing value
            {"timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A"},  # Missing id
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 3
        assert result["average_value"] == 0.0
        assert result["category_summary"] == {}

    def test_process_empty_records(self):
        """Test processing empty dataset."""
        result = DatasetProcessor.process("ds_001", [])

        assert result["record_count"] == 0
        assert result["invalid_records"] == 0
        assert result["average_value"] == 0.0
        assert result["category_summary"] == {}

    def test_process_all_invalid_records(self):
        """Test processing dataset with all invalid records."""
        records = [
            {"id": "r1", "timestamp": "invalid", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": "bad", "category": "B"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 2
        assert result["average_value"] == 0.0
        assert result["category_summary"] == {}

    def test_process_float_values(self):
        """Test processing records with float values."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10.5, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20.3, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["average_value"] == pytest.approx(15.4, abs=0.01)

    def test_validate_record_null_fields(self):
        """Test that null values in required fields are invalid."""
        records = [
            {"id": None, "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": None, "value": 20, "category": "B"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": None, "category": "A"},
            {"id": "r4", "timestamp": "2026-01-01T10:03:00Z", "value": 30, "category": None},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 4
        assert result["invalid_records"] == 4

    def test_process_empty_category(self):
        """Test that empty category strings are invalid."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": ""},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 1
        assert result["category_summary"] == {"A": 1}

    def test_process_non_list_records(self):
        """Test handling of non-list records parameter."""
        result = DatasetProcessor.process("ds_001", None)

        assert result["record_count"] == 0
        assert result["invalid_records"] == 0

    def test_multiple_categories(self):
        """Test aggregation with many categories."""
        records = [
            {
                "id": f"r{i}",
                "timestamp": "2026-01-01T10:00:00Z",
                "value": i,
                "category": chr(65 + (i % 5)),
            }
            for i in range(1, 11)
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 10
        assert result["invalid_records"] == 0
        assert len(result["category_summary"]) == 5  # A, B, C, D, E

    # ====================== NUMERIC EDGE CASES ======================
    def test_process_negative_values(self):
        """Test processing records with negative values."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": -10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "B"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": -5, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        assert result["average_value"] == pytest.approx(1.67, abs=0.01)  # (-10 + 20 + -5) / 3
        assert result["category_summary"] == {"A": 2, "B": 1}

    def test_process_zero_values(self):
        """Test processing records with zero values."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 0, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 10, "category": "A"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 0, "category": "B"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        assert result["average_value"] == pytest.approx(3.33, abs=0.01)  # (0 + 10 + 0) / 3
        assert result["category_summary"] == {"A": 2, "B": 1}

    def test_process_very_large_numbers(self):
        """Test processing records with very large numeric values."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 1e10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 2e10, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 0
        assert result["average_value"] == pytest.approx(1.5e10, rel=1e-9)

    def test_process_very_small_values(self):
        """Test processing records with very small numeric values."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 0.1, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 0.3, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 0
        # Average is (0.1 + 0.3) / 2 = 0.2, rounded to 2 decimals = 0.2
        assert result["average_value"] == 0.2

    def test_process_mixed_int_float_types(self):
        """Test processing with mixed integer and float values."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20.5, "category": "A"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["average_value"] == pytest.approx(20.17, abs=0.01)

    def test_process_value_as_string_number(self):
        """Test that value field as string (even if numeric) is invalid."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": "10", "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 1
        assert result["average_value"] == 20.0

    # ====================== TIMESTAMP EDGE CASES ======================
    def test_process_various_iso_formats(self):
        """Test processing records with different valid ISO 8601 formats."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:00:00+00:00", "value": 20, "category": "A"},
            {"id": "r3", "timestamp": "2026-01-01T10:00:00", "value": 30, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        # All should be valid
        assert result["record_count"] == 3
        assert result["invalid_records"] == 0

    def test_process_invalid_timestamp_formats(self):
        """Test that invalid timestamp formats are rejected."""
        records = [
            {"id": "r1", "timestamp": "01/01/2026", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "invalid-date", "value": 20, "category": "A"},
            {"id": "r3", "timestamp": "2026-13-45T99:99:99Z", "value": 30, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 3

    def test_process_timestamp_with_milliseconds(self):
        """Test timestamp with milliseconds precision."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00.123Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:00:00.999999Z", "value": 20, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 0

    # ====================== ID & CATEGORY EDGE CASES ======================
    def test_process_special_characters_in_id(self):
        """Test records with special characters in id field."""
        records = [
            {"id": "r-1_v2", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r@#$%", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "B"},
            {"id": "r 1", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        assert result["average_value"] == 20.0

    def test_process_special_characters_in_category(self):
        """Test records with special characters in category field."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A-1"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "B_2"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "C/D"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        assert result["category_summary"] == {"A-1": 1, "B_2": 1, "C/D": 1}

    def test_process_unicode_in_id_category(self):
        """Test records with unicode characters in id/category."""
        records = [
            {
                "id": "r1_日本",
                "timestamp": "2026-01-01T10:00:00Z",
                "value": 10,
                "category": "カテゴリA",
            },
            {
                "id": "r2_中文",
                "timestamp": "2026-01-01T10:01:00Z",
                "value": 20,
                "category": "类别B",
            },
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 0
        assert len(result["category_summary"]) == 2

    def test_process_very_long_id_category(self):
        """Test records with very long id and category strings."""
        long_id = "r" + "x" * 1000
        long_category = "C" * 1000

        records = [
            {
                "id": long_id,
                "timestamp": "2026-01-01T10:00:00Z",
                "value": 10,
                "category": long_category,
            },
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 0
        assert result["category_summary"][long_category] == 1

    def test_process_case_sensitive_categories(self):
        """Test that category names are case-sensitive."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "A"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "a"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        assert result["category_summary"] == {"A": 2, "a": 1}

    def test_process_numeric_category_names(self):
        """Test that numeric strings as categories work correctly."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": "1"},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "2"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "1"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["category_summary"] == {"1": 2, "2": 1}

    def test_process_category_with_spaces(self):
        """Test categories with leading/trailing/internal spaces."""
        records = [
            {"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 10, "category": " A "},
            {"id": "r2", "timestamp": "2026-01-01T10:01:00Z", "value": 20, "category": "A"},
            {"id": "r3", "timestamp": "2026-01-01T10:02:00Z", "value": 30, "category": "A B"},
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 3
        assert result["invalid_records"] == 0
        # Spaces should be preserved (not trimmed) - different categories
        assert len(result["category_summary"]) == 3

    # ====================== DATASET LEVEL EDGE CASES ======================
    def test_process_all_same_values(self):
        """Test with all records having same value."""
        records = [
            {"id": f"r{i}", "timestamp": "2026-01-01T10:00:00Z", "value": 42, "category": "A"}
            for i in range(5)
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 5
        assert result["invalid_records"] == 0
        assert result["average_value"] == 42.0

    def test_process_single_valid_record(self):
        """Test with just one valid record."""
        records = [{"id": "r1", "timestamp": "2026-01-01T10:00:00Z", "value": 100, "category": "A"}]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 1
        assert result["invalid_records"] == 0
        assert result["average_value"] == 100.0
        assert result["category_summary"] == {"A": 1}

    def test_process_many_records(self):
        """Test processing a large number of records."""
        records = [
            {
                "id": f"r{i}",
                "timestamp": "2026-01-01T10:00:00Z",
                "value": i,
                "category": f"C{i % 10}",
            }
            for i in range(1, 1001)
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 1000
        assert result["invalid_records"] == 0
        assert result["average_value"] == pytest.approx(500.5, abs=1)
        assert len(result["category_summary"]) == 10

    def test_process_extra_fields_ignored(self):
        """Test that extra fields in records are ignored."""
        records = [
            {
                "id": "r1",
                "timestamp": "2026-01-01T10:00:00Z",
                "value": 10,
                "category": "A",
                "extra": "ignored",
                "another": 123,
            },
            {
                "id": "r2",
                "timestamp": "2026-01-01T10:01:00Z",
                "value": 20,
                "category": "B",
                "metadata": {"nested": "data"},
            },
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 2
        assert result["invalid_records"] == 0
        assert result["average_value"] == 15.0

    def test_process_mixing_valid_with_various_invalid_types(self):
        """Test mixing valid records with various types of invalid data."""
        records = [
            {
                "id": "r1",
                "timestamp": "2026-01-01T10:00:00Z",
                "value": 10,
                "category": "A",
            },  # Valid
            {"id": "r2", "value": 20, "category": "B"},  # Missing timestamp
            {
                "id": "r3",
                "timestamp": "2026-01-01T10:02:00Z",
                "value": "bad",
                "category": "C",
            },  # Invalid value (string)
            {"timestamp": "2026-01-01T10:03:00Z", "value": 40, "category": "D"},  # Missing id
            {"id": "r5", "timestamp": "2026-01-01T10:04:00Z", "value": 50},  # Missing category
        ]

        result = DatasetProcessor.process("ds_001", records)

        assert result["record_count"] == 5
        assert result["invalid_records"] == 4
        assert result["average_value"] == 10.0
        assert result["category_summary"] == {"A": 1}
