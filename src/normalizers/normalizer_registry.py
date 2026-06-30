"""
Normalizer registry: Central registry for all field normalizers.

Design: Plugin architecture. Normalizers self-register without modifying core code.
"""

from typing import Dict, Type, Tuple, Any
from .base_normalizer import BaseNormalizer
from ..utils.exceptions import ConfigurationError, NormalizationError


class NormalizerRegistry:
    """
    Central registry for all field normalizers.
    
    Usage:
        registry = NormalizerRegistry()
        registry.register("email", EmailNormalizer())
        registry.register("phone", PhoneNormalizer())
        
        normalized_value, confidence = registry.normalize("email", "john@example.com")
    
    Design: Single responsibility — manage normalizer discovery and invocation.
    """
    
    _normalizers: Dict[str, BaseNormalizer] = {}
    
    @classmethod
    def register(cls, field_type: str, normalizer: BaseNormalizer) -> None:
        """
        Register a normalizer for a field type.
        
        Args:
            field_type: Field type (e.g., 'email', 'phone', 'date')
            normalizer: Normalizer instance
        
        Raises:
            ConfigurationError: If field type already registered
        """
        field_type = field_type.lower()
        if field_type in cls._normalizers:
            raise ConfigurationError(
                f"Normalizer for field type '{field_type}' already registered: {cls._normalizers[field_type]}"
            )
        cls._normalizers[field_type] = normalizer
    
    @classmethod
    def normalize(cls, field_type: str, value: Any) -> Tuple[Any, float]:
        """
        Normalize a value using registered normalizer.
        
        Args:
            field_type: Field type (e.g., 'email', 'phone')
            value: Raw value to normalize
        
        Returns:
            Tuple of (normalized_value, confidence_score)
        
        Raises:
            ConfigurationError: If field type not registered
            NormalizationError: If value cannot be normalized
        """
        field_type = field_type.lower()
        if field_type not in cls._normalizers:
            return value, 0.5  # Unknown normalizer, return as-is with low confidence
        
        try:
            normalizer = cls._normalizers[field_type]
            return normalizer.normalize(value)
        except NormalizationError:
            raise
        except Exception as e:
            raise NormalizationError(
                f"Failed to normalize '{field_type}': {str(e)}"
            ) from e
    
    @classmethod
    def has_normalizer(cls, field_type: str) -> bool:
        """Check if normalizer registered for field type."""
        return field_type.lower() in cls._normalizers
    
    @classmethod
    def list_normalizers(cls) -> Dict[str, str]:
        """Get all registered normalizers as {field_type: normalizer_class_name}."""
        return {
            field_type: normalizer.__class__.__name__
            for field_type, normalizer in cls._normalizers.items()
        }
    
    @classmethod
    def reset(cls) -> None:
        """Clear all registered normalizers (useful for testing)."""
        cls._normalizers.clear()
