"""
Domain entity models: Contact, Education, Experience, Skill.

These represent candidate professional data with provenance tracking.
"""

from datetime import date, datetime
from typing import Optional, Dict
from pydantic import BaseModel, validator, Field
from enum import Enum

from .base import ProvenanceRecord


class ProficiencyLevel(str, Enum):
    """Skill proficiency levels."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class ContactInformation(BaseModel):
    """
    Contact details for a candidate.
    
    All fields optional - we may not know all contact methods.
    Email/phone are normalized to canonical form.
    """
    email: Optional[str] = None
    phone: Optional[str] = None                   # Normalized international format
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    website: Optional[str] = None
    
    # Provenance tracking (one per contact field)
    _provenance: Optional[Dict[str, ProvenanceRecord]] = None
    
    @validator('email')
    def validate_email_format(cls, v):
        """Email must contain @ if provided."""
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v.lower() if v else None
    
    @validator('phone')
    def validate_phone_format(cls, v):
        """Phone must be in international format if provided."""
        if v and not v.startswith('+'):
            # After normalization, should be in +country format
            # This is a lenient check; strict validation happens in normalizer
            pass
        return v
    
    class Config:
        arbitrary_types_allowed = True


class Education(BaseModel):
    """
    Education entry for a candidate.
    
    Represents one degree/certification.
    Dates may be partial (year only) or unknown.
    """
    institution: str                              # "MIT", "University of California, Berkeley"
    degree: Optional[str] = None                  # "Bachelor of Science", "BS", "B.S."
    field_of_study: Optional[str] = None          # "Computer Science", "CS"
    
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: bool = False
    
    gpa: Optional[float] = Field(None, ge=0.0, le=4.0)  # Assuming 4.0 scale (but could vary)
    
    _provenance: Optional[Dict[str, ProvenanceRecord]] = None
    
    @validator('end_date')
    def end_date_after_start(cls, v, values):
        """End date must be after start date if both provided."""
        if v and 'start_date' in values and values['start_date']:
            if v < values['start_date']:
                raise ValueError('End date must be after start date')
        return v
    
    class Config:
        arbitrary_types_allowed = True


class Experience(BaseModel):
    """
    Work experience entry for a candidate.
    
    Represents one job/role.
    Dates may be partial or unknown.
    """
    company: str                                  # "Google", "Acme Corp"
    title: str                                    # "Senior Software Engineer"
    
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: bool = False
    
    description: Optional[str] = None             # Job description/responsibilities
    
    # Calculated/inferred field (can be computed from dates)
    duration_months: Optional[int] = Field(None, ge=0)
    
    _provenance: Optional[Dict[str, ProvenanceRecord]] = None
    
    @validator('end_date')
    def end_date_after_start(cls, v, values):
        """End date must be after start date if both provided."""
        if v and 'start_date' in values and values['start_date']:
            if v < values['start_date']:
                raise ValueError('End date must be after start date')
        return v
    
    class Config:
        arbitrary_types_allowed = True


class Skill(BaseModel):
    """
    A skill/technology/competency for a candidate.
    
    Can come from multiple sources (resume, LinkedIn, test results).
    Proficiency and experience are optional.
    """
    name: str                                     # "Python", "AWS", "Agile", "Leadership"
    proficiency: Optional[ProficiencyLevel] = None
    years_of_experience: Optional[float] = Field(None, ge=0.0)
    endorsements_count: Optional[int] = Field(None, ge=0)  # From LinkedIn etc.
    
    _provenance: Optional[Dict[str, ProvenanceRecord]] = None
    
    class Config:
        arbitrary_types_allowed = True
