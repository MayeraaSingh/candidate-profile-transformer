"""
Merge strategies: Deterministic conflict resolution for candidate data.

When multiple sources provide conflicting values for the same field,
these strategies decide which value wins and why.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Tuple
from datetime import datetime, date

from ..models import CandidateFragment, ConfidenceRecord


class MergeStrategy(ABC):
    """
    Base for merge conflict resolution strategies.
    
    Given conflicting values from multiple sources, a strategy:
    - Decides which value to choose
    - Returns the chosen value + ConfidenceRecord explaining the decision
    """
    
    @abstractmethod
    def resolve(self,
                field_name: str,
                values: Dict[str, Tuple[Any, float]],
                fragments: List[CandidateFragment]) -> Tuple[Any, ConfidenceRecord]:
        """
        Resolve a conflict for a field.
        
        Args:
            field_name: Field being merged (e.g., "email", "phone")
            values: Dict mapping source_name to (value, confidence)
                   e.g., {"resume.pdf": ("john@example.com", 0.95), "csv": ("john@ex.com", 0.8)}
            fragments: List of CandidateFragments (for reference data like timestamps)
        
        Returns:
            Tuple of (chosen_value, ConfidenceRecord explaining decision)
        """
        pass
    
    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Unique name for this strategy."""
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(strategy='{self.strategy_name}')"


class SourcePriorityStrategy(MergeStrategy):
    """
    Conflict resolution: Choose value from highest-priority source.
    
    Configured with an ordered list of sources (e.g., ["resume.pdf", "recruiter.csv", "linkedin.json"]).
    Respects this order when multiple sources have values.
    """
    
    def __init__(self, source_priority: List[str]):
        """
        Initialize with source priority order.
        
        Args:
            source_priority: Ordered list of source names, highest priority first
                           e.g., ["resume.pdf", "recruiter.csv", "linkedin.json"]
        """
        self.source_priority = source_priority
    
    @property
    def strategy_name(self) -> str:
        return "source_priority"
    
    def resolve(self,
                field_name: str,
                values: Dict[str, Tuple[Any, float]],
                fragments: List[CandidateFragment]) -> Tuple[Any, ConfidenceRecord]:
        """
        Choose value from highest-priority source.
        """
        # Find highest priority source that has a value
        chosen_source = None
        chosen_value = None
        chosen_confidence = 0.0
        
        for source in self.source_priority:
            if source in values:
                chosen_source = source
                chosen_value, chosen_confidence = values[source]
                break
        
        # If no source in priority list, use first available
        if chosen_source is None:
            chosen_source = list(values.keys())[0]
            chosen_value, chosen_confidence = values[chosen_source]
        
        # Build alternative values dict (exclude chosen source)
        alternatives = {
            source: value
            for source, (value, _) in values.items()
            if source != chosen_source
        }
        
        reason = (
            f"Source priority strategy: '{chosen_source}' has highest priority "
            f"among {len(values)} source(s). "
            f"Priority order: {self.source_priority}"
        )
        
        record = ConfidenceRecord(
            field=field_name,
            chosen_value=chosen_value,
            alternative_values=alternatives,
            agreement_count=1,  # Only one source chosen
            merge_strategy_used=self.strategy_name,
            reason=reason,
            confidence=chosen_confidence * 0.95  # Slight reduction for merge uncertainty
        )
        
        return chosen_value, record


class AgreementStrategy(MergeStrategy):
    """
    Conflict resolution: Choose value that multiple sources agree on.
    
    If multiple sources have the same value, choose it with increased confidence.
    If no agreement, fall back to highest-confidence value.
    """
    
    @property
    def strategy_name(self) -> str:
        return "agreement"
    
    def resolve(self,
                field_name: str,
                values: Dict[str, Tuple[Any, float]],
                fragments: List[CandidateFragment]) -> Tuple[Any, ConfidenceRecord]:
        """
        Choose value with most agreement among sources.
        """
        if not values:
            raise ValueError("No values to merge")
        
        # Count agreement: group values by (str representation, value type)
        agreement_count = {}
        for source, (value, conf) in values.items():
            # Use str() to compare values that may have type differences
            key = str(value)
            if key not in agreement_count:
                agreement_count[key] = {
                    'sources': [],
                    'value': value,
                    'avg_confidence': 0.0
                }
            agreement_count[key]['sources'].append(source)
        
        # Find value with most agreement
        best_agreement = max(agreement_count.values(), key=lambda x: len(x['sources']))
        
        chosen_value = best_agreement['value']
        sources_agreeing = best_agreement['sources']
        
        # Calculate average confidence of agreeing sources
        avg_conf = sum(values[s][1] for s in sources_agreeing) / len(sources_agreeing)
        
        # Agreement bonus: +0.1 confidence if 2+ sources agree, +0.15 if 3+
        confidence_bonus = min(0.15, (len(sources_agreeing) - 1) * 0.1)
        final_confidence = min(1.0, avg_conf + confidence_bonus)
        
        # Alternative values
        alternatives = {
            source: value
            for source, (value, _) in values.items()
            if source not in sources_agreeing
        }
        
        reason = (
            f"Agreement strategy: {len(sources_agreeing)} source(s) agree on this value "
            f"({', '.join(sources_agreeing)}). "
            f"Confidence: {avg_conf:.2f} + {confidence_bonus:.2f} bonus = {final_confidence:.2f}"
        )
        
        record = ConfidenceRecord(
            field=field_name,
            chosen_value=chosen_value,
            alternative_values=alternatives,
            agreement_count=len(sources_agreeing),
            merge_strategy_used=self.strategy_name,
            reason=reason,
            confidence=final_confidence
        )
        
        return chosen_value, record


class HighestConfidenceStrategy(MergeStrategy):
    """
    Conflict resolution: Choose value with highest extraction confidence.
    
    Ignores sources; simply picks the value with highest confidence score.
    """
    
    @property
    def strategy_name(self) -> str:
        return "highest_confidence"
    
    def resolve(self,
                field_name: str,
                values: Dict[str, Tuple[Any, float]],
                fragments: List[CandidateFragment]) -> Tuple[Any, ConfidenceRecord]:
        """
        Choose value with highest confidence.
        """
        if not values:
            raise ValueError("No values to merge")
        
        # Find value with highest confidence
        best_source = max(values.items(), key=lambda x: x[1][1])
        chosen_source, (chosen_value, chosen_confidence) = best_source
        
        # Alternatives
        alternatives = {
            source: value
            for source, (value, _) in values.items()
            if source != chosen_source
        }
        
        reason = (
            f"Highest confidence strategy: '{chosen_source}' has highest confidence "
            f"({chosen_confidence:.2f}) among {len(values)} source(s)"
        )
        
        record = ConfidenceRecord(
            field=field_name,
            chosen_value=chosen_value,
            alternative_values=alternatives,
            agreement_count=1,
            merge_strategy_used=self.strategy_name,
            reason=reason,
            confidence=chosen_confidence
        )
        
        return chosen_value, record


class RecencyStrategy(MergeStrategy):
    """
    Conflict resolution: Choose value from most recently updated source.
    
    Uses timestamps from fragments to determine recency.
    Applies penalty if data is very old (>2 years).
    """
    
    @property
    def strategy_name(self) -> str:
        return "recency"
    
    def resolve(self,
                field_name: str,
                values: Dict[str, Tuple[Any, float]],
                fragments: List[CandidateFragment]) -> Tuple[Any, ConfidenceRecord]:
        """
        Choose value from most recent source.
        """
        if not values or not fragments:
            raise ValueError("Need both values and fragments for recency strategy")
        
        # Build mapping of source to timestamp
        source_timestamps = {}
        for fragment in fragments:
            source_timestamps[fragment.source] = fragment.extraction_timestamp
        
        # Find most recent source
        chosen_source = None
        most_recent_time = None
        
        for source in values.keys():
            if source in source_timestamps:
                timestamp = source_timestamps[source]
                if most_recent_time is None or timestamp > most_recent_time:
                    most_recent_time = timestamp
                    chosen_source = source
        
        if chosen_source is None:
            # Fallback: use first source
            chosen_source = list(values.keys())[0]
            most_recent_time = None
        
        chosen_value, chosen_confidence = values[chosen_source]
        
        # Apply age penalty (lower confidence if data is old)
        age_penalty = 0.0
        if most_recent_time:
            age_days = (datetime.now() - most_recent_time).days
            if age_days > 730:  # > 2 years
                age_penalty = -0.1
            elif age_days > 365:  # > 1 year
                age_penalty = -0.05
        
        final_confidence = max(0.0, chosen_confidence + age_penalty)
        
        # Alternatives
        alternatives = {
            source: value
            for source, (value, _) in values.items()
            if source != chosen_source
        }
        
        reason = (
            f"Recency strategy: '{chosen_source}' is most recent "
            f"(extracted: {most_recent_time.isoformat() if most_recent_time else 'unknown'}). "
            f"Age penalty: {age_penalty:.2f}"
        )
        
        record = ConfidenceRecord(
            field=field_name,
            chosen_value=chosen_value,
            alternative_values=alternatives,
            agreement_count=1,
            merge_strategy_used=self.strategy_name,
            reason=reason,
            confidence=final_confidence
        )
        
        return chosen_value, record


class CompositeStrategy(MergeStrategy):
    """
    Conflict resolution: Apply multiple strategies in order with precedence.
    
    Example:
    - First try agreement strategy (if 2+ sources agree, use that)
    - If no agreement, try source priority (use highest priority source)
    - Fall back to highest confidence
    """
    
    def __init__(self, strategies: List[Tuple[str, MergeStrategy, float]]):
        """
        Initialize with ordered list of strategies.
        
        Args:
            strategies: List of (strategy_name, strategy, weight) tuples
                       applied in order, first non-None result wins
        """
        self.strategies = strategies
    
    @property
    def strategy_name(self) -> str:
        return "composite"
    
    def resolve(self,
                field_name: str,
                values: Dict[str, Tuple[Any, float]],
                fragments: List[CandidateFragment]) -> Tuple[Any, ConfidenceRecord]:
        """
        Apply strategies in order, use first successful result.
        """
        for strategy_name, strategy, weight in self.strategies:
            try:
                chosen_value, record = strategy.resolve(field_name, values, fragments)
                # Adjust confidence by weight
                record.confidence = record.confidence * weight
                record.reason = f"Composite strategy: {strategy_name}. {record.reason}"
                return chosen_value, record
            except Exception:
                continue
        
        # Fallback to highest confidence if all fail
        if not values:
            raise ValueError("No values to merge")
        
        best_source = max(values.items(), key=lambda x: x[1][1])
        chosen_source, (chosen_value, chosen_confidence) = best_source
        
        record = ConfidenceRecord(
            field=field_name,
            chosen_value=chosen_value,
            alternative_values={
                s: v for s, (v, _) in values.items() if s != chosen_source
            },
            agreement_count=1,
            merge_strategy_used="fallback_highest_confidence",
            reason="All composite strategies failed, using highest confidence fallback",
            confidence=chosen_confidence
        )
        
        return chosen_value, record
