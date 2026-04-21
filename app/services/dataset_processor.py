from datetime import datetime
from typing import Any, Dict, List
import iso8601


class DatasetProcessor:
    """
    Pure business logic for processing datasets.
    Zero infrastructure dependencies - can be tested independently.
    """

    @staticmethod
    def _validate_record(record: Dict[str, Any]) -> tuple[bool, Dict[str, Any]]:
        """
        Validate a single record.

        Returns:
            (is_valid: bool, validated_record: dict or empty dict if invalid)
        """
        # Check required fields exist
        required_fields = {"id", "timestamp", "value", "category"}
        if not isinstance(record, dict):
            return False, {}

        if not all(field in record for field in required_fields):
            return False, {}

        # Validate id (must be string, non-null)
        if not isinstance(record.get("id"), str) or not record.get("id"):
            return False, {}

        # Validate timestamp (ISO-8601 format)
        timestamp_str = record.get("timestamp")
        if not isinstance(timestamp_str, str):
            return False, {}
        try:
            iso8601.parse_date(timestamp_str)
        except (ValueError, TypeError):
            return False, {}

        # Validate value (must be numeric type, not string representation)
        value = record.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False, {}
        try:
            float(value)
        except (ValueError, TypeError):
            return False, {}

        # Validate category (must be string, non-null)
        category = record.get("category")
        if not isinstance(category, str) or not category:
            return False, {}

        return True, {
            "id": record["id"],
            "timestamp": timestamp_str,
            "value": float(value),
            "category": category,
        }

    @staticmethod
    def process(dataset_id: str, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Process a list of records and produce aggregated statistics.

        Args:
            dataset_id: Identifier for the dataset
            records: List of record dictionaries

        Returns:
            Dictionary with processing result:
            {
                "dataset_id": str,
                "record_count": int,
                "category_summary": {category: count, ...},
                "average_value": float,
                "invalid_records": int
            }
        """
        if not isinstance(records, list):
            records = []

        valid_records = []
        invalid_count = 0
        category_counts = {}
        total_value = 0.0

        # Process each record
        for record in records:
            is_valid, validated = DatasetProcessor._validate_record(record)

            if is_valid:
                valid_records.append(validated)
                category = validated["category"]
                category_counts[category] = category_counts.get(category, 0) + 1
                total_value += validated["value"]
            else:
                invalid_count += 1

        # Compute average value
        average_value = total_value / len(valid_records) if valid_records else 0.0

        return {
            "dataset_id": dataset_id,
            "record_count": len(records),
            "category_summary": category_counts,
            "average_value": round(average_value, 2),
            "invalid_records": invalid_count,
        }
