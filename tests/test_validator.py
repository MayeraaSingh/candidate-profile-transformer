"""
Unit tests for the output validation engine.

Tests JSON Schema validation for all projection types.
"""

import pytest
import json
import tempfile
from pathlib import Path
from src.validator import OutputValidator


class TestOutputValidator:
    """Test output validation functionality."""

    @pytest.fixture
    def validator(self):
        """Create a validator with sample schemas."""
        v = OutputValidator()

        # Load test schemas
        schemas_dir = Path(__file__).parent.parent / "schemas"

        schema_files = {
            "candidate_minimal_v1": "candidate_minimal_v1.json",
            "candidate_standard_v1": "candidate_standard_v1.json",
            "candidate_detailed_v1": "candidate_detailed_v1.json",
            "candidate_flat_v1": "candidate_flat_v1.json",
        }

        for schema_name, filename in schema_files.items():
            schema_path = schemas_dir / filename
            if schema_path.exists():
                v.load_schema_from_file(schema_name, str(schema_path))

        return v

    def test_validate_minimal_valid_data(self, validator):
        """Validator should accept valid minimal projection."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
        }

        result = validator.validate(data, "candidate_minimal_v1")
        assert result.is_valid

    def test_validate_minimal_missing_required_field(self, validator):
        """Validator should reject minimal projection missing required field."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            # Missing email
        }

        result = validator.validate(data, "candidate_minimal_v1")
        assert not result.is_valid
        assert len(result.errors) > 0

    def test_validate_standard_valid_data(self, validator):
        """Validator should accept valid standard projection."""
        data = {
            "candidate_id": "id123",
            "name": {
                "first": "John",
                "last": "Doe",
                "full": "John Doe",
            },
            "contact": {
                "email": "john@example.com",
            },
            "professional": {},
            "skills": [],
            "experience": [],
            "education": [],
            "metadata": {},
        }

        result = validator.validate(data, "candidate_standard_v1")
        assert result.is_valid

    def test_validate_standard_invalid_structure(self, validator):
        """Validator should reject standard with invalid structure."""
        data = {
            "candidate_id": "id123",
            "name": "John Doe",  # Should be object, not string
            "contact": {
                "email": "john@example.com",
            },
        }

        result = validator.validate(data, "candidate_standard_v1")
        assert not result.is_valid

    def test_validate_detailed_with_quality_metrics(self, validator):
        """Validator should accept detailed with quality metrics."""
        data = {
            "candidate_id": "id123",
            "name": {
                "first": "John",
                "last": "Doe",
                "full": "John Doe",
            },
            "contact": {
                "email": "john@example.com",
            },
            "professional": {},
            "skills": [],
            "experience": [],
            "education": [],
            "metadata": {},
            "quality_metrics": {
                "overall_confidence": 0.85,
            },
            "merge_decisions": [],
            "provenance": {},
        }

        result = validator.validate(data, "candidate_detailed_v1")
        assert result.is_valid

    def test_validate_flat_valid_data(self, validator):
        """Validator should accept valid flat projection."""
        data = {
            "candidate_id": "id123",
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "overall_confidence": 0.85,
        }

        result = validator.validate(data, "candidate_flat_v1")
        assert result.is_valid

    def test_validate_flat_invalid_confidence(self, validator):
        """Validator should validate confidence bounds."""
        data = {
            "candidate_id": "id123",
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "overall_confidence": 1.5,  # Invalid: > 1.0
        }

        result = validator.validate(data, "candidate_flat_v1")
        assert not result.is_valid

    def test_list_schemas(self, validator):
        """Validator should list all loaded schemas."""
        schemas = validator.list_schemas()
        assert "candidate_minimal_v1" in schemas
        assert "candidate_standard_v1" in schemas

    def test_get_schema(self, validator):
        """Validator should retrieve loaded schema."""
        schema = validator.get_schema("candidate_minimal_v1")
        assert schema is not None
        assert "$schema" in schema or "type" in schema

    def test_load_schema_from_file(self):
        """Validator should load schema from JSON file."""
        validator = OutputValidator()

        # Create temporary schema file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            schema = {
                "$schema": "http://json-schema.org/draft-7/schema#",
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                },
                "required": ["name"],
            }
            json.dump(schema, f)
            f.flush()

            validator.load_schema_from_file("test_schema", f.name)

            assert validator.get_schema("test_schema") is not None

            Path(f.name).unlink()

    def test_validation_error_messages(self, validator):
        """Validator should provide meaningful error messages."""
        data = {
            "first_name": "John",
            # Missing last_name (required)
            # Missing email (required)
        }

        result = validator.validate(data, "candidate_minimal_v1")
        assert not result.is_valid
        assert len(result.errors) >= 2
        assert any("required" in str(e) for e in result.errors)

    def test_validate_with_extra_fields(self, validator):
        """Validator should allow extra fields (not in schema)."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "extra_field": "should be allowed",  # Extra field
        }

        result = validator.validate(data, "candidate_minimal_v1")
        assert result.is_valid

    def test_validate_empty_strings(self, validator):
        """Validator should handle empty strings appropriately."""
        data = {
            "first_name": "John",
            "last_name": "",  # Empty string
            "email": "john@example.com",
        }

        result = validator.validate(data, "candidate_minimal_v1")
        # Should validate - schema determines if empty is allowed


class TestValidationResult:
    """Test validation result object."""

    def test_validation_result_valid(self, validator):
        """Valid result should have is_valid=True."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
        }

        result = validator.validate(data, "candidate_minimal_v1")

        assert result.is_valid is True
        assert result.errors == []

    def test_validation_result_invalid(self, validator):
        """Invalid result should have is_valid=False and errors."""
        data = {
            "first_name": "John",
            # Missing required fields
        }

        result = validator.validate(data, "candidate_minimal_v1")

        assert result.is_valid is False
        assert len(result.errors) > 0
