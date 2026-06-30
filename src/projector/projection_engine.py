"""
Projection engine: Maps CanonicalCandidate to various output schemas.

Designs:
- Plugin architecture for different output formats
- Configuration-driven field selection/mapping/nesting
- Supports: minimal (contact + top skills), standard (full profile), detailed (with confidence)
"""

from typing import Dict, Any, Optional, List
from .base_projector import BaseProjector
from ..models import CanonicalCandidate
from ..utils.exceptions import ProjectionError


class MinimalProjector(BaseProjector):
    """Projects to minimal schema: core identity + top 5 skills."""
    
    @property
    def projection_name(self) -> str:
        return "minimal"
    
    @property
    def target_schema(self) -> str:
        return "candidate_minimal_v1"
    
    def project(self, candidate: CanonicalCandidate) -> Dict[str, Any]:
        """Project to minimal schema: name, email, top skills."""
        if not candidate.first_name or not candidate.last_name:
            raise ProjectionError("Missing required: first_name and last_name")
        
        # Get top 5 skills by endorsements or alphabetically
        top_skills = sorted(
            candidate.skills,
            key=lambda s: (-(s.endorsements_count or 0), s.name)
        )[:5]
        
        return {
            "first_name": candidate.first_name,
            "last_name": candidate.last_name,
            "email": candidate.contact.email,
            "phone": candidate.contact.phone,
            "top_skills": [s.name for s in top_skills],
        }


class StandardProjector(BaseProjector):
    """Projects to standard schema: full professional profile."""
    
    @property
    def projection_name(self) -> str:
        return "standard"
    
    @property
    def target_schema(self) -> str:
        return "candidate_standard_v1"
    
    def project(self, candidate: CanonicalCandidate) -> Dict[str, Any]:
        """Project to standard schema: complete profile without confidence details."""
        if not candidate.first_name or not candidate.last_name:
            raise ProjectionError("Missing required: first_name and last_name")
        
        return {
            "candidate_id": candidate.candidate_id,
            "name": {
                "first": candidate.first_name,
                "last": candidate.last_name,
                "full": candidate.full_name,
            },
            "contact": {
                "email": candidate.contact.email,
                "phone": candidate.contact.phone,
                "linkedin": candidate.contact.linkedin_url,
                "github": candidate.contact.github_url,
                "website": candidate.contact.website,
            },
            "professional": {
                "headline": candidate.headline,
                "location": candidate.location,
                "summary": getattr(candidate, 'summary', None),
            },
            "skills": [
                {
                    "name": s.name,
                    "proficiency": s.proficiency,
                    "years": s.years_of_experience,
                    "endorsements": s.endorsements_count or 0,
                }
                for s in candidate.skills
            ],
            "experience": [
                {
                    "company": e.company,
                    "title": e.title,
                    "is_current": e.is_current,
                    "duration_months": e.duration_months,
                    "description": e.description,
                }
                for e in candidate.experience
            ],
            "education": [
                {
                    "institution": e.institution,
                    "degree": e.degree,
                    "field": e.field_of_study,
                    "gpa": e.gpa,
                    "is_current": e.is_current,
                }
                for e in candidate.education
            ],
            "metadata": {
                "created_at": candidate.created_at.isoformat() if candidate.created_at else None,
                "processed_at": candidate.processed_at.isoformat() if candidate.processed_at else None,
            }
        }


class DetailedProjector(BaseProjector):
    """Projects to detailed schema: full profile + confidence scores + merge decisions."""
    
    @property
    def projection_name(self) -> str:
        return "detailed"
    
    @property
    def target_schema(self) -> str:
        return "candidate_detailed_v1"
    
    def project(self, candidate: CanonicalCandidate) -> Dict[str, Any]:
        """Project to detailed schema: everything including confidence and provenance."""
        if not candidate.first_name or not candidate.last_name:
            raise ProjectionError("Missing required: first_name and last_name")
        
        # Start with standard projection
        standard = StandardProjector().project(candidate)
        
        # Add confidence data
        standard["quality_metrics"] = {
            "overall_confidence": candidate.overall_confidence,
            "field_confidences": candidate.field_confidences,
            "total_years_experience": candidate.total_years_of_experience,
        }
        
        # Add merge metadata
        if candidate.merge_decisions:
            standard["merge_decisions"] = [
                {
                    "field": md.field,
                    "chosen_value": str(md.chosen_value),
                    "alternatives": [str(v) for v in md.alternative_values],
                    "strategy": md.merge_strategy_used,
                    "confidence": md.confidence,
                    "reason": md.reason,
                }
                for md in candidate.merge_decisions
            ]
        
        # Add provenance chain
        if candidate.provenance:
            standard["provenance"] = {
                key: {
                    "source": val.get("source") if isinstance(val, dict) else None,
                    "parser": val.get("parser") if isinstance(val, dict) else None,
                    "extraction_method": val.get("extraction_method") if isinstance(val, dict) else None,
                    "extraction_confidence": val.get("extraction_confidence") if isinstance(val, dict) else None,
                }
                for key, val in candidate.provenance.items()
            }
        
        return standard


class FlatProjector(BaseProjector):
    """Projects to flat schema: single-level dict (no nesting)."""
    
    @property
    def projection_name(self) -> str:
        return "flat"
    
    @property
    def target_schema(self) -> str:
        return "candidate_flat_v1"
    
    def project(self, candidate: CanonicalCandidate) -> Dict[str, Any]:
        """Project to flat schema: all fields flattened (skills, experience as pipe-separated strings)."""
        if not candidate.first_name or not candidate.last_name:
            raise ProjectionError("Missing required: first_name and last_name")
        
        return {
            "candidate_id": candidate.candidate_id,
            "first_name": candidate.first_name,
            "last_name": candidate.last_name,
            "full_name": candidate.full_name,
            "email": candidate.contact.email,
            "phone": candidate.contact.phone,
            "linkedin_url": candidate.contact.linkedin_url,
            "github_url": candidate.contact.github_url,
            "website": candidate.contact.website,
            "headline": candidate.headline,
            "location": candidate.location,
            "skills": " | ".join([s.name for s in candidate.skills]),
            "skills_with_proficiency": " | ".join([f"{s.name} ({s.proficiency})" for s in candidate.skills]),
            "experience": " | ".join([f"{e.title} at {e.company}" for e in candidate.experience]),
            "education": " | ".join([f"{e.degree} in {e.field_of_study} from {e.institution}" for e in candidate.education]),
            "total_years_experience": candidate.total_years_of_experience,
            "overall_confidence": candidate.overall_confidence,
        }


class ProjectionEngine:
    """
    Central projection engine.
    
    Manages multiple projectors and coordinates projection to different target schemas.
    
    Usage:
        engine = ProjectionEngine()
        minimal = engine.project(candidate, "minimal")
        standard = engine.project(candidate, "standard")
        detailed = engine.project(candidate, "detailed")
    """
    
    def __init__(self):
        """Initialize with built-in projectors."""
        self.projectors: Dict[str, BaseProjector] = {}
        
        # Register built-in projectors
        self.register_projector(MinimalProjector())
        self.register_projector(StandardProjector())
        self.register_projector(DetailedProjector())
        self.register_projector(FlatProjector())
    
    def register_projector(self, projector: BaseProjector) -> None:
        """
        Register a projection strategy.
        
        Args:
            projector: BaseProjector instance
        """
        self.projectors[projector.projection_name] = projector
    
    def project(self, candidate: CanonicalCandidate, projection_name: str = "standard") -> Dict[str, Any]:
        """
        Project candidate to target schema.
        
        Args:
            candidate: CanonicalCandidate to project
            projection_name: Name of target projection (default: "standard")
        
        Returns:
            Dict matching target schema
        
        Raises:
            ProjectionError: If projection not found or projection fails
        """
        if projection_name not in self.projectors:
            available = list(self.projectors.keys())
            raise ProjectionError(
                f"Projection '{projection_name}' not found. Available: {available}"
            )
        
        projector = self.projectors[projection_name]
        return projector.project(candidate)
    
    def list_projections(self) -> Dict[str, str]:
        """Get available projections as {name: target_schema}."""
        return {
            name: projector.target_schema
            for name, projector in self.projectors.items()
        }
    
    def get_projector(self, projection_name: str) -> BaseProjector:
        """Get projector instance for a projection name."""
        if projection_name not in self.projectors:
            raise ProjectionError(f"Projection '{projection_name}' not registered")
        return self.projectors[projection_name]
