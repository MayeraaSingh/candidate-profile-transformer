"""
Normalizers package: Plugin architecture for field normalizers.

All normalizers inherit from BaseNormalizer and register with NormalizerRegistry.
"""

from .base_normalizer import BaseNormalizer
from .normalizer_registry import NormalizerRegistry
from .concrete_normalizers import (
    EmailNormalizer,
    PhoneNormalizer,
    DateNormalizer,
    LocationNormalizer,
    SkillNormalizer,
    DegreeNormalizer,
    NameNormalizer,
)

__all__ = [
    "BaseNormalizer",
    "NormalizerRegistry",
    "EmailNormalizer",
    "PhoneNormalizer",
    "DateNormalizer",
    "LocationNormalizer",
    "SkillNormalizer",
    "DegreeNormalizer",
    "NameNormalizer",
]
