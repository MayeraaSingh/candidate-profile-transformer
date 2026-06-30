"""
Merger package: Orchestrate merging of candidate fragments into canonical form.

Includes:
- Merge strategies (source priority, agreement, recency, highest confidence, composite)
- Strategy registry (plugin architecture)
- Confidence calculator (explainable scoring)
- Candidate merger (main orchestrator)
"""

from .merge_strategy import (
    MergeStrategy,
    SourcePriorityStrategy,
    AgreementStrategy,
    HighestConfidenceStrategy,
    RecencyStrategy,
    CompositeStrategy,
)
from .strategy_registry import StrategyRegistry
from .confidence_engine import ConfidenceCalculator
from .candidate_merger import CandidateMerger
from ..models import ConfidenceRecord

__all__ = [
    "MergeStrategy",
    "SourcePriorityStrategy",
    "AgreementStrategy",
    "HighestConfidenceStrategy",
    "RecencyStrategy",
    "CompositeStrategy",
    "StrategyRegistry",
    "ConfidenceCalculator",
    "ConfidenceRecord",
    "CandidateMerger",
]
