"""
Confidence engine: Calculate explainable (non-statistical) confidence scores.

Confidence is calculated based on documented rules, not magic numbers.
Every score is explainable and traceable.
"""

from typing import Dict, List, Tuple, Any
from datetime import datetime

from ..models import (
    CandidateFragment,
    CanonicalCandidate,
    ConfidenceRecord,
    ExtractionMethod,
)


class ConfidenceCalculator:
    """
    Calculate confidence scores for merged candidate data.
    
    Confidence rules (all documented):
    1. Source reliability: Different sources have different baseline confidences
    2. Agreement multiplier: More sources agreeing = higher confidence
    3. Extraction method: Regex < regex < inferred < direct_mapping
    4. Normalization uncertainty: Some normalizations are ambiguous
    5. Age penalty: Very old data (>2 years) gets reduced confidence
    
    Design: Transparent, explainable, deterministic.
    Every confidence score has documented reasoning.
    """
    
    # Configurable source reliability weights
    SOURCE_RELIABILITY = {
        "resume.pdf": 0.90,
        "recruiter.csv": 0.85,
        "linkedin.json": 0.75,
    }
    
    # Extraction method confidence weights
    EXTRACTION_METHOD_CONFIDENCE = {
        ExtractionMethod.DIRECT_MAPPING: 1.0,
        ExtractionMethod.PARSED: 0.95,
        ExtractionMethod.REGEX_PATTERN: 0.85,
        ExtractionMethod.INFERRED: 0.70,
        ExtractionMethod.MANUAL: 0.80,
    }
    
    def __init__(self,
                 source_reliability: Dict[str, float] = None,
                 extraction_method_weights: Dict[ExtractionMethod, float] = None):
        """
        Initialize calculator with optional custom weights.
        
        Args:
            source_reliability: Override source reliability weights
            extraction_method_weights: Override extraction method weights
        """
        if source_reliability:
            self.SOURCE_RELIABILITY = source_reliability
        if extraction_method_weights:
            self.EXTRACTION_METHOD_CONFIDENCE = extraction_method_weights
    
    def calculate_field_confidence(self,
                                   field_name: str,
                                   chosen_value: Any,
                                   fragments: List[CandidateFragment],
                                   merge_decision: ConfidenceRecord) -> float:
        """
        Calculate confidence for a specific field after merge.
        
        Args:
            field_name: Field being scored (e.g., "email")
            chosen_value: The value that was chosen
            fragments: All candidate fragments
            merge_decision: The merge decision record (contains strategy info)
        
        Returns:
            Confidence score 0.0 to 1.0
        """
        # Start with merge decision confidence
        confidence = merge_decision.confidence
        
        # Rule 1: Adjust based on agreement
        if merge_decision.agreement_count > 1:
            # More agreement = more confidence
            agreement_bonus = min(0.15, (merge_decision.agreement_count - 1) * 0.05)
            confidence = min(1.0, confidence + agreement_bonus)
        
        # Rule 2: Adjust based on data age
        # (merge_decision timestamp-based penalty already applied)
        
        # Rule 3: Adjust based on source reliability
        # (merge strategy already considered this)
        
        # Rule 4: Field-specific confidence adjustments
        # Email, phone are highly reliable if present
        if field_name in ["email", "phone", "candidate_id"]:
            if chosen_value:
                confidence = min(1.0, confidence + 0.05)
        
        # Skills, experience less reliable (more room for error)
        elif field_name in ["skills", "experience", "education"]:
            confidence = max(0.0, confidence - 0.05)
        
        return round(confidence, 3)
    
    def calculate_overall_confidence(self, candidate: CanonicalCandidate) -> float:
        """
        Calculate overall confidence for candidate (average of fields).
        
        Args:
            candidate: Canonical candidate with all merge decisions
        
        Returns:
            Overall confidence 0.0 to 1.0
        """
        if not candidate.field_confidences:
            return 0.5  # Default if no field confidences
        
        # Weight fields by importance
        field_weights = {
            'first_name': 1.5,
            'last_name': 1.5,
            'email': 1.5,
            'phone': 1.2,
            'headline': 0.8,
            'location': 0.7,
            'skills': 1.0,
            'experience': 1.0,
            'education': 0.9,
        }
        
        total_weight = 0.0
        weighted_confidence = 0.0
        
        for field_name, field_conf in candidate.field_confidences.items():
            weight = field_weights.get(field_name, 1.0)
            weighted_confidence += field_conf * weight
            total_weight += weight
        
        overall = weighted_confidence / total_weight if total_weight > 0 else 0.5
        return round(min(1.0, max(0.0, overall)), 3)
    
    def get_confidence_explanation(self, field_name: str, confidence: float) -> str:
        """
        Get human-readable explanation for a confidence score.
        
        Args:
            field_name: Field name
            confidence: Confidence score
        
        Returns:
            Explanation text
        """
        if confidence >= 0.95:
            return f"Very high confidence (multiple sources agree, high-quality extraction)"
        elif confidence >= 0.85:
            return f"High confidence (good agreement or high-reliability source)"
        elif confidence >= 0.70:
            return f"Medium confidence (partial agreement or moderate extraction method)"
        elif confidence >= 0.50:
            return f"Low confidence (limited agreement or pattern-based extraction)"
        else:
            return f"Very low confidence (ambiguous or single low-reliability source)"
    
    def validate_confidence(self, value: float) -> Tuple[bool, str]:
        """
        Validate confidence score.
        
        Args:
            value: Confidence value to validate
        
        Returns:
            Tuple of (is_valid, message)
        """
        if not isinstance(value, (int, float)):
            return False, f"Confidence must be numeric, got {type(value)}"
        
        if not 0.0 <= value <= 1.0:
            return False, f"Confidence must be 0.0-1.0, got {value}"
        
        return True, "Valid confidence score"
    
    def calculate_extraction_confidence(self,
                                       extraction_method: ExtractionMethod,
                                       source: str) -> float:
        """
        Calculate confidence for a value extraction.
        
        Args:
            extraction_method: How was value extracted
            source: Which source (for reliability weighting)
        
        Returns:
            Confidence 0.0 to 1.0
        """
        method_weight = self.EXTRACTION_METHOD_CONFIDENCE.get(extraction_method, 0.5)
        source_weight = self.SOURCE_RELIABILITY.get(source, 0.7)
        
        # Combine: method weight + source weight influence
        confidence = (method_weight * 0.6) + (source_weight * 0.4)
        return round(min(1.0, max(0.0, confidence)), 3)
