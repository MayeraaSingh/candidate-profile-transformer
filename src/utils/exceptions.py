"""
Custom exception hierarchy for the transformation pipeline.

Provides specific, catchable exceptions for different failure modes.
"""


class CandidateTransformationError(Exception):
    """Base exception for all candidate transformation errors."""
    pass


class ParsingError(CandidateTransformationError):
    """Raised when a parser fails to extract data from a source."""
    pass


class NormalizationError(CandidateTransformationError):
    """Raised when normalization of a field value fails."""
    pass


class MergeError(CandidateTransformationError):
    """Raised when merge operation fails."""
    pass


class ProjectionError(CandidateTransformationError):
    """Raised when projection to output schema fails."""
    pass


class ValidationError(CandidateTransformationError):
    """Raised when output validation fails."""
    pass


class ConfigurationError(CandidateTransformationError):
    """Raised when configuration is invalid."""
    pass
