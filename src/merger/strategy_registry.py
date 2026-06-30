"""
Merge strategy registry: Central registry for merge conflict resolution strategies.

Design: Plugin architecture. Strategies self-register without modifying core code.
"""

from typing import Dict, Type, Tuple, Any, List

from .merge_strategy import MergeStrategy
from ..models import CandidateFragment
from ..utils.exceptions import ConfigurationError


class StrategyRegistry:
    """
    Central registry for merge strategies.
    
    Usage:
        registry = StrategyRegistry()
        registry.register("source_priority", SourcePriorityStrategy(priority_list))
        registry.register("agreement", AgreementStrategy())
        
        strategy = registry.get_strategy("email")  # Get strategy for field type
        chosen_value, confidence_record = strategy.resolve(...)
    
    Design: Single responsibility — manage strategy discovery and selection.
    """
    
    _strategy_for_field: Dict[str, MergeStrategy] = {}
    _available_strategies: Dict[str, MergeStrategy] = {}
    
    @classmethod
    def register_strategy(cls, strategy_name: str, strategy: MergeStrategy) -> None:
        """
        Register a merge strategy.
        
        Args:
            strategy_name: Name for the strategy (e.g., "source_priority")
            strategy: Strategy instance
        
        Raises:
            ConfigurationError: If strategy name already registered
        """
        if strategy_name in cls._available_strategies:
            raise ConfigurationError(
                f"Strategy '{strategy_name}' already registered: {cls._available_strategies[strategy_name]}"
            )
        cls._available_strategies[strategy_name] = strategy
    
    @classmethod
    def assign_strategy_to_field(cls, field_name: str, strategy_name: str) -> None:
        """
        Assign a strategy to a field type.
        
        Args:
            field_name: Field that should use this strategy (e.g., "email", "phone")
            strategy_name: Name of registered strategy
        
        Raises:
            ConfigurationError: If strategy not found
        """
        if strategy_name not in cls._available_strategies:
            raise ConfigurationError(
                f"Strategy '{strategy_name}' not registered. "
                f"Available strategies: {list(cls._available_strategies.keys())}"
            )
        cls._strategy_for_field[field_name] = cls._available_strategies[strategy_name]
    
    @classmethod
    def get_strategy(cls, field_name: str) -> MergeStrategy:
        """
        Get strategy for a field.
        
        Args:
            field_name: Field name (e.g., "email")
        
        Returns:
            Strategy instance
        
        Raises:
            ConfigurationError: If no strategy assigned to field
        """
        if field_name not in cls._strategy_for_field:
            # Return first available strategy as fallback
            if not cls._available_strategies:
                raise ConfigurationError(
                    f"No strategy registered for field '{field_name}' and no strategies available"
                )
            return list(cls._available_strategies.values())[0]
        
        return cls._strategy_for_field[field_name]
    
    @classmethod
    def list_available_strategies(cls) -> Dict[str, str]:
        """Get all available strategies as {name: class_name}."""
        return {
            name: strategy.__class__.__name__
            for name, strategy in cls._available_strategies.items()
        }
    
    @classmethod
    def list_field_assignments(cls) -> Dict[str, str]:
        """Get all field to strategy assignments as {field: strategy_name}."""
        # Find strategy name for each field assignment
        result = {}
        for field, strategy in cls._strategy_for_field.items():
            strategy_name = None
            for name, strat in cls._available_strategies.items():
                if strat is strategy:
                    strategy_name = name
                    break
            if strategy_name:
                result[field] = strategy_name
        return result
    
    @classmethod
    def reset(cls) -> None:
        """Clear all registered strategies (useful for testing)."""
        cls._strategy_for_field.clear()
        cls._available_strategies.clear()
