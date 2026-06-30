"""
Pipeline models: CandidateFragment and CanonicalCandidate.

CandidateFragment: Raw output from a parser (one source).
CanonicalCandidate: Merged, normalized, final unified candidate model.
"""

from datetime import datetime, date
from typing import Optional, Dict, List
from pydantic import BaseModel, Field, validator

from .base import ProvenanceRecord, ConfidenceRecord
from .entities import ContactInformation, Education, Experience, Skill


class CandidateFragment(BaseModel):
    """
    Output from a single parser. Represents one candidate extracted from one source.
    
    Minimal processing (no merge/conflict resolution happens here).
    Contains raw extracted values with full provenance.
    Each field includes its extraction method and confidence.
    
    Design: CandidateFragment is "single-source truth" — all data from one file/API.
    Multiple fragments are merged into CanonicalCandidate later.
    """
    
    # Source metadata
    source: str                                    # e.g., "recruiter.csv", "resume.pdf", "linkedin.json"
    parser_type: str                              # e.g., "CSVParser", "ResumeParser", "JSONParser"
    extraction_timestamp: datetime
    extraction_confidence: float = Field(ge=0.0, le=1.0)  # Overall confidence in this fragment
    
    # Identity
    candidate_id: Optional[str] = None             # May not be available from all sources
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    
    # Contact
    contact: Optional[ContactInformation] = None
    
    # Professional info
    headline: Optional[str] = None                 # Job title / professional headline
    summary: Optional[str] = None                  # Professional summary
    location: Optional[str] = None                 # Will be normalized later
    
    # Collections
    skills: List[Skill] = []
    experience: List[Experience] = []
    education: List[Education] = []
    
    # Provenance: tracks origin of every field
    _provenance: Optional[Dict[str, ProvenanceRecord]] = None
    
    class Config:
        arbitrary_types_allowed = True
        json_encoders = {datetime: lambda v: v.isoformat(), date: lambda v: v.isoformat()}


class CanonicalCandidate(BaseModel):
    """
    Unified candidate model after normalization, merge, and confidence calculation.
    
    This is the "single source of truth" for a candidate.
    It's ready to be projected into output schemas.
    
    Design principles:
    - All conflicts resolved (no duplicates/ambiguity)
    - All values normalized to canonical form
    - Full audit trail: why each field was chosen, from which sources
    - Confidence scores on every field
    - Ready for projection to multiple output formats
    """
    
    # Required identity fields (must always be present)
    candidate_id: str = Field(min_length=1)       # Generated if not from source
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    full_name: str = Field(min_length=1)
    
    # Contact (must have at least one method to reach candidate)
    contact: ContactInformation
    
    # Professional info
    headline: Optional[str] = None
    summary: Optional[str] = None
    location: Optional[str] = None                # Normalized location (e.g., "San Francisco, CA, USA")
    
    # Collections (deduplicated, normalized)
    experience: List[Experience] = []
    education: List[Education] = []
    skills: List[Skill] = []
    
    # Calculated fields
    total_years_of_experience: Optional[float] = Field(None, ge=0.0)  # Calculated from experience
    
    # Quality & explainability
    overall_confidence: float = Field(ge=0.0, le=1.0)          # Average confidence across fields
    field_confidences: Dict[str, float] = {}                   # Per-field confidence scores
    merge_decisions: List[ConfidenceRecord] = []               # Why each field was chosen
    provenance: Dict[str, ProvenanceRecord] = {}               # Full audit trail per field
    
    # Metadata
    created_at: datetime
    processed_at: datetime
    
    class Config:
        arbitrary_types_allowed = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
    
    @validator('first_name', 'last_name', 'full_name')
    def names_not_empty(cls, v):
        """Names must not be empty strings."""
        if v is not None and len(v.strip()) == 0:
            raise ValueError('Name cannot be empty')
        return v.strip() if v else v


# Type aliases for clarity in function signatures
CandidateFragments = List[CandidateFragment]
CanonicalCandidates = List[CanonicalCandidate]
