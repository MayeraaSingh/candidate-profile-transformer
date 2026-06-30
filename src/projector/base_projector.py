"""
Base projector: Abstract interface for output projection.

Design: Plugin architecture. Each projection strategy projects CanonicalCandidate to target schema.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from ..models import CanonicalCandidate


class BaseProjector(ABC):
    """
    Abstract base class for projection strategies.
    
    A projector transforms a CanonicalCandidate into a target output schema.
    Different projectors support different output formats (flat, nested, abbreviated, etc.).
    
    Usage:
        projector = MyProjector(config)
        projected = projector.project(canonical_candidate)  # Returns dict matching target schema
    
    Design: Single responsibility — project to one target schema. No validation (that's validator's job).
    """
    
    @abstractmethod
    def project(self, candidate: CanonicalCandidate) -> Dict[str, Any]:
        """
        Project a canonical candidate to target output schema.
        
        Args:
            candidate: CanonicalCandidate to project
        
        Returns:
            Dict matching target output schema (field names, structure, values as defined)
        
        Raises:
            ProjectionError: If projection fails (missing required fields, etc.)
        """
        pass
    
    @property
    @abstractmethod
    def projection_name(self) -> str:
        """Return name of this projection (e.g., 'minimal', 'standard', 'detailed')."""
        pass
    
    @property
    @abstractmethod
    def target_schema(self) -> str:
        """Return target schema name this projector outputs (e.g., 'candidate_minimal_v1')."""
        pass
