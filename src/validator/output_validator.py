"""
Output validator: Validates projected candidate data against JSON schemas.

Design: Uses jsonschema library for validation. Configurable schemas for different output types.
"""

from typing import Dict, Any, List, Optional
import json
from pathlib import Path
from jsonschema import validate, ValidationError, Draft7Validator
from ..utils.exceptions import ValidationError as CandidateValidationError


class OutputValidator:
    """
    Validates projected candidate output against JSON Schema.
    
    Usage:
        validator = OutputValidator()
        validator.load_schema('candidate_standard_v1', schema_path)
        result = validator.validate(projected_dict, 'candidate_standard_v1')
        if result.is_valid:
            print("Valid")
        else:
            print(result.errors)
    
    Design: Centralized schema management. Multiple schemas supported for different output types.
    """
    
    def __init__(self):
        """Initialize validator with empty schema store."""
        self.schemas: Dict[str, Dict[str, Any]] = {}
    
    def load_schema(self, schema_name: str, schema: Dict[str, Any]) -> None:
        """
        Load a JSON Schema.
        
        Args:
            schema_name: Name/ID for this schema (e.g., 'candidate_standard_v1')
            schema: Dict with JSON Schema definition
        
        Raises:
            ValidationError: If schema is invalid
        """
        try:
            # Validate schema itself
            Draft7Validator.check_schema(schema)
            self.schemas[schema_name] = schema
        except Exception as e:
            raise CandidateValidationError(f"Invalid schema '{schema_name}': {str(e)}")
    
    def load_schema_from_file(self, schema_name: str, file_path: str) -> None:
        """
        Load a JSON Schema from file.
        
        Args:
            schema_name: Name/ID for this schema
            file_path: Path to JSON schema file
        
        Raises:
            ValidationError: If file not found or invalid JSON
        """
        try:
            path = Path(file_path)
            with open(path) as f:
                schema = json.load(f)
            self.load_schema(schema_name, schema)
        except FileNotFoundError:
            raise CandidateValidationError(f"Schema file not found: {file_path}")
        except json.JSONDecodeError as e:
            raise CandidateValidationError(f"Invalid JSON in {file_path}: {str(e)}")
    
    def validate(self, data: Dict[str, Any], schema_name: str) -> 'ValidationResult':
        """
        Validate data against schema.
        
        Args:
            data: Dict to validate
            schema_name: Name of schema to use
        
        Returns:
            ValidationResult with is_valid flag and errors list
        """
        if schema_name not in self.schemas:
            return ValidationResult(
                is_valid=False,
                errors=[f"Schema '{schema_name}' not loaded. Available: {list(self.schemas.keys())}"]
            )
        
        schema = self.schemas[schema_name]
        errors = []
        
        try:
            validate(instance=data, schema=schema)
            return ValidationResult(is_valid=True, errors=[])
        except ValidationError as e:
            # Collect all validation errors
            validator = Draft7Validator(schema)
            for error in sorted(validator.iter_errors(data), key=str):
                path = " -> ".join(str(p) for p in error.path) if error.path else "root"
                errors.append(f"[{path}] {error.message}")
            
            return ValidationResult(is_valid=False, errors=errors)
    
    def list_schemas(self) -> List[str]:
        """Get all loaded schema names."""
        return list(self.schemas.keys())
    
    def get_schema(self, schema_name: str) -> Optional[Dict[str, Any]]:
        """Get a schema by name."""
        return self.schemas.get(schema_name)


class ValidationResult:
    """Result of validation check."""
    
    def __init__(self, is_valid: bool, errors: List[str]):
        """
        Args:
            is_valid: Whether validation passed
            errors: List of error messages (empty if valid)
        """
        self.is_valid = is_valid
        self.errors = errors
    
    def __str__(self) -> str:
        """Human-readable result."""
        if self.is_valid:
            return "VALID"
        else:
            error_str = "\n  ".join(self.errors)
            return f"INVALID:\n  {error_str}"
    
    def __repr__(self) -> str:
        return f"ValidationResult(is_valid={self.is_valid}, errors={len(self.errors)})"
