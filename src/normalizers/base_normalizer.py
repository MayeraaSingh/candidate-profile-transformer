"""
Abstract base class for all field normalizers.

Every normalizer (email, phone, date, etc.) must inherit from BaseNormalizer
and implement the normalize() method.

Design principle: Normalizers are stateless, deterministic functions that
transform raw values into canonical form and return confidence scores.
"""

from abc import ABC, abstractmethod
from typing import Any, Tuple

from ..utils.exceptions import NormalizationError


class BaseNormalizer(ABC):
    """
    Abstract base for field normalizers.
    
    A normalizer transforms a raw extracted value into canonical form.
    For example:
    - EmailNormalizer: "John.Doe@EXAMPLE.COM" → "john.doe@example.com"
    - PhoneNormalizer: "202-555-0173" → "+1-202-555-0173"
    - DateNormalizer: "Jan 5, 2020" → date(2020, 1, 5)
    
    Design: Stateless, deterministic, reusable across all parsers.
    """
    
    @abstractmethod
    def normalize(self, value: Any) -> Tuple[Any, float]:
        """
        Normalize a raw value into canonical form.
        
        Args:
            value: Raw extracted value
        
        Returns:
            Tuple of (normalized_value, confidence_score)
            where confidence_score is 0.0 to 1.0:
            - 1.0: Perfect confidence (unambiguous normalization)
            - 0.9: High confidence (standard format)
            - 0.7: Medium confidence (some interpretation needed)
            - 0.5: Low confidence (ambiguous, multiple interpretations)
        
        Raises:
            NormalizationError: If value cannot be normalized
        """
        pass
    
    @property
    @abstractmethod
    def field_type(self) -> str:
        """
        Field type this normalizer handles.
        
        Returns:
            e.g., 'email', 'phone', 'date', 'location', 'skill', 'degree'
        """
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(field_type='{self.field_type}')"
