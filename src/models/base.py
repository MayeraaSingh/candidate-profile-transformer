"""
Base data models for provenance and confidence tracking.

These models ensure every extracted value is traceable and explainable:
- ProvenanceRecord: tracks origin, extraction method, confidence of each value
- ConfidenceRecord: explains why a merged value was chosen in conflict resolution
"""

from datetime import datetime
from typing import Any, Optional
from enum import Enum
from pydantic import BaseModel, Field


class ExtractionMethod(str, Enum):
    """Methods used to extract values from source data."""
    DIRECT_MAPPING = "direct_mapping"      # CSV column → field, direct assignment
    REGEX_PATTERN = "regex_pattern"        # Pattern matching (email, phone)
    INFERRED = "inferred"                  # Calculated/inferred (e.g., full_name from first + last)
    PARSED = "parsed"                      # Custom parsing logic
    MANUAL = "manual"                      # User-provided


class ProvenanceRecord(BaseModel):
    """
    Audit trail for a single extracted value.
    
    Answers: Where did this value come from? How was it extracted?
    What confidence do we have in it? What normalization was applied?
    """
    source: str                                    # e.g., "resume.pdf", "recruiter.csv", "linkedin.json"
    parser: str                                    # e.g., "ResumeParser", "CSVParser", "JSONParser"
    field: str                                     # Field name: "email", "phone", "experience[0].company"
    
    extraction_method: ExtractionMethod           # How was it extracted?
    extraction_confidence: float = Field(ge=0.0, le=1.0)  # 0.0 to 1.0
    
    raw_value: Any                                 # The original extracted value before normalization
    
    normalization_applied: Optional[str] = None   # e.g., "email_normalizer", "phone_normalizer", None
    normalization_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    
    timestamp: datetime                            # When extracted
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ConfidenceRecord(BaseModel):
    """
    Explains a merge conflict resolution decision.
    
    Answers: Why was this value chosen? What other values existed?
    How many sources agreed? What was the merge strategy?
    """
    field: str                                     # Field that had conflict: "email", "phone", etc.
    chosen_value: Any                              # The value we chose
    
    alternative_values: dict[str, Any] = {}       # {source: value} - alternatives we didn't choose
    agreement_count: int = Field(ge=0)            # How many sources had the same value as chosen?
    
    merge_strategy_used: str                       # e.g., "source_priority", "agreement", "recency", "highest_confidence"
    reason: str                                    # Human-readable explanation
    
    confidence: float = Field(ge=0.0, le=1.0)    # Final confidence in this decision
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
