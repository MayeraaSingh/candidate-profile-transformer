"""
Concrete field normalizers.

Each normalizer transforms raw extracted values into canonical form.
"""

from typing import Any, Tuple, Optional
import re
from datetime import datetime, date

from ..utils.exceptions import NormalizationError
from .base_normalizer import BaseNormalizer


class EmailNormalizer(BaseNormalizer):
    """Normalize email addresses to lowercase canonical form."""
    
    @property
    def field_type(self) -> str:
        return "email"
    
    def normalize(self, value: Any) -> Tuple[Any, float]:
        """
        Normalize email to lowercase.
        
        Returns: (email_lowercase, confidence)
        Confidence is 1.0 if format looks valid, 0.0 if invalid.
        """
        if not value:
            raise NormalizationError("Email cannot be empty")
        
        email = str(value).strip()
        
        # Basic email validation
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            raise NormalizationError(f"Invalid email format: {email}")
        
        normalized = email.lower()
        return normalized, 1.0


class PhoneNormalizer(BaseNormalizer):
    """Normalize phone numbers to international format (+1-XXX-XXX-XXXX)."""
    
    @property
    def field_type(self) -> str:
        return "phone"
    
    def normalize(self, value: Any) -> Tuple[Any, float]:
        """
        Normalize phone to international format.
        
        Supports:
        - (202) 555-0173
        - 202-555-0173
        - 2025550173
        - +1-202-555-0173
        
        Returns: (phone_normalized, confidence)
        """
        if not value:
            raise NormalizationError("Phone cannot be empty")
        
        phone = str(value).strip()
        
        # Remove common formatting characters
        digits = re.sub(r'[^\d+]', '', phone)
        
        if not digits:
            raise NormalizationError(f"No digits found in phone: {phone}")
        
        # Handle US numbers (most common)
        if digits.startswith('+1'):
            # Already international format
            normalized = digits
        elif digits.startswith('1') and len(digits) == 11:
            # US number without +
            normalized = f"+{digits}"
        elif len(digits) == 10:
            # US number without country code
            normalized = f"+1{digits}"
        else:
            # Assume international format (confidence lower)
            normalized = f"+{digits}" if not digits.startswith('+') else digits
            return normalized, 0.7
        
        # Format as +1-XXX-XXX-XXXX for readability
        if len(normalized) == 12 and normalized.startswith('+1'):
            normalized = f"+1-{normalized[2:5]}-{normalized[5:8]}-{normalized[8:]}"
        
        return normalized, 1.0


class DateNormalizer(BaseNormalizer):
    """Normalize dates to ISO format (YYYY-MM-DD)."""
    
    @property
    def field_type(self) -> str:
        return "date"
    
    def normalize(self, value: Any) -> Tuple[Optional[date], float]:
        """
        Normalize date string to date object.
        
        Handles various formats:
        - 2020-01-15
        - 01/15/2020
        - Jan 15, 2020
        - January 15, 2020
        
        Returns: (date_object, confidence)
        Confidence is 1.0 if unambiguous, lower if interpretation needed.
        """
        if not value:
            raise NormalizationError("Date cannot be empty")
        
        date_str = str(value).strip()
        
        # Try parsing with common formats
        formats = [
            '%Y-%m-%d',        # 2020-01-15
            '%Y/%m/%d',        # 2020/01/15
            '%m/%d/%Y',        # 01/15/2020
            '%m-%d-%Y',        # 01-15-2020
            '%B %d, %Y',       # January 15, 2020
            '%b %d, %Y',       # Jan 15, 2020
            '%Y',              # 2020 (just year)
        ]
        
        for fmt in formats:
            try:
                parsed = datetime.strptime(date_str, fmt)
                # Return date object, high confidence
                return parsed.date(), 1.0
            except ValueError:
                continue
        
        # If we can't parse, raise error
        raise NormalizationError(f"Cannot parse date: {date_str}")


class LocationNormalizer(BaseNormalizer):
    """Normalize location strings."""
    
    @property
    def field_type(self) -> str:
        return "location"
    
    def normalize(self, value: Any) -> Tuple[str, float]:
        """
        Normalize location (basic).
        
        Future: Could standardize against geocoding database.
        For now: just clean whitespace and title case.
        
        Returns: (location_cleaned, confidence)
        """
        if not value:
            raise NormalizationError("Location cannot be empty")
        
        location = str(value).strip()
        
        # Title case common format
        # "san francisco, CA" → "San Francisco, CA"
        normalized = ', '.join(
            part.strip().title() 
            for part in location.split(',')
        )
        
        return normalized, 0.8  # Medium confidence without geocoding


class SkillNormalizer(BaseNormalizer):
    """Normalize skill names (standardize spelling variations)."""
    
    @property
    def field_type(self) -> str:
        return "skill"
    
    # Common skill mappings (could be loaded from config)
    SKILL_MAPPINGS = {
        'python': 'Python',
        'py': 'Python',
        'java': 'Java',
        'javascript': 'JavaScript',
        'js': 'JavaScript',
        'typescript': 'TypeScript',
        'ts': 'TypeScript',
        'react': 'React',
        'reactjs': 'React',
        'angular': 'Angular',
        'angularjs': 'AngularJS',
        'vue': 'Vue.js',
        'vuejs': 'Vue.js',
        'aws': 'AWS',
        'gcp': 'Google Cloud',
        'google cloud': 'Google Cloud',
        'azure': 'Azure',
        'kubernetes': 'Kubernetes',
        'k8s': 'Kubernetes',
        'docker': 'Docker',
        'sql': 'SQL',
        'postgresql': 'PostgreSQL',
        'postgres': 'PostgreSQL',
        'mongodb': 'MongoDB',
        'mongo': 'MongoDB',
        'redis': 'Redis',
        'elasticsearch': 'Elasticsearch',
        'git': 'Git',
        'github': 'GitHub',
        'gitlab': 'GitLab',
        'ci/cd': 'CI/CD',
        'cicd': 'CI/CD',
        'agile': 'Agile',
        'scrum': 'Scrum',
        'jira': 'Jira',
    }
    
    def normalize(self, value: Any) -> Tuple[str, float]:
        """
        Normalize skill name.
        
        Maps common variations to canonical names.
        
        Returns: (skill_canonical, confidence)
        """
        if not value:
            raise NormalizationError("Skill cannot be empty")
        
        skill = str(value).strip()
        skill_lower = skill.lower()
        
        # Check if we have a mapping
        if skill_lower in self.SKILL_MAPPINGS:
            canonical = self.SKILL_MAPPINGS[skill_lower]
            return canonical, 1.0
        
        # No mapping, return as-is with lower confidence
        return skill, 0.6


class DegreeNormalizer(BaseNormalizer):
    """Normalize degree names (expand abbreviations)."""
    
    @property
    def field_type(self) -> str:
        return "degree"
    
    # Common degree mappings
    DEGREE_MAPPINGS = {
        'ba': 'Bachelor of Arts',
        'b.a.': 'Bachelor of Arts',
        'b.a': 'Bachelor of Arts',
        'bs': 'Bachelor of Science',
        'b.s.': 'Bachelor of Science',
        'b.s': 'Bachelor of Science',
        'b.tech': 'Bachelor of Technology',
        'btech': 'Bachelor of Technology',
        'ma': 'Master of Arts',
        'm.a.': 'Master of Arts',
        'ms': 'Master of Science',
        'm.s.': 'Master of Science',
        'm.s': 'Master of Science',
        'mba': 'Master of Business Administration',
        'm.b.a.': 'Master of Business Administration',
        'phd': 'Doctor of Philosophy',
        'ph.d.': 'Doctor of Philosophy',
        'md': 'Doctor of Medicine',
        'm.d.': 'Doctor of Medicine',
        'jd': 'Juris Doctor',
        'j.d.': 'Juris Doctor',
        'associate': 'Associate Degree',
        'diploma': 'Diploma',
    }
    
    def normalize(self, value: Any) -> Tuple[str, float]:
        """
        Normalize degree name.
        
        Expands abbreviations to full names.
        
        Returns: (degree_canonical, confidence)
        """
        if not value:
            raise NormalizationError("Degree cannot be empty")
        
        degree = str(value).strip()
        degree_lower = degree.lower()
        
        # Check if we have a mapping
        if degree_lower in self.DEGREE_MAPPINGS:
            canonical = self.DEGREE_MAPPINGS[degree_lower]
            return canonical, 1.0
        
        # If already full name, return as-is
        if len(degree) > 5:  # Likely already expanded
            return degree, 0.8
        
        # Short, unknown abbreviation
        return degree, 0.5


class NameNormalizer(BaseNormalizer):
    """Normalize person names (title case, handle prefixes)."""
    
    @property
    def field_type(self) -> str:
        return "name"
    
    # Name prefixes/suffixes to preserve case
    PREFIXES = {'dr.', 'mr.', 'mrs.', 'ms.', 'prof.', 'sir', 'madame'}
    SUFFIXES = {'jr.', 'sr.', 'i', 'ii', 'iii', 'iv'}
    
    def normalize(self, value: Any) -> Tuple[str, float]:
        """
        Normalize name to title case.
        
        Handles prefixes (Dr., Mr.) and suffixes (Jr., Sr.).
        
        Returns: (name_normalized, confidence)
        """
        if not value:
            raise NormalizationError("Name cannot be empty")
        
        name = str(value).strip()
        
        # Handle suffixes like Jr., Sr.
        suffix_pattern = r'\s+(jr\.?|sr\.?|i+v?)\s*$'
        suffix_match = re.search(suffix_pattern, name, re.IGNORECASE)
        suffix = ''
        if suffix_match:
            suffix = name[suffix_match.start():]
            name = name[:suffix_match.start()]
        
        # Title case
        normalized = ' '.join(word.capitalize() for word in name.split())
        
        # Restore suffix
        if suffix:
            normalized += suffix.lower()
        
        return normalized, 1.0
