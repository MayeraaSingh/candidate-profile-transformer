"""
Models package: Data structures for the transformation pipeline.

Exports all model classes for use throughout the application.
"""

from .base import (
    ProvenanceRecord,
    ConfidenceRecord,
    ExtractionMethod,
)

from .entities import (
    ContactInformation,
    Education,
    Experience,
    Skill,
    ProficiencyLevel,
)

from .candidate import (
    CandidateFragment,
    CanonicalCandidate,
    CandidateFragments,
    CanonicalCandidates,
)

__all__ = [
    # Base
    "ProvenanceRecord",
    "ConfidenceRecord",
    "ExtractionMethod",
    # Entities
    "ContactInformation",
    "Education",
    "Experience",
    "Skill",
    "ProficiencyLevel",
    # Candidate models
    "CandidateFragment",
    "CanonicalCandidate",
    "CandidateFragments",
    "CanonicalCandidates",
]
