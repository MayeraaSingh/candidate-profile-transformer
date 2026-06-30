"""
Parser registry: Central registry for all available parsers.

Design: Plugin architecture. Parsers self-register without modifying core code.
"""

from typing import Dict, Type, Optional, List
from pathlib import Path

from .base_parser import BaseParser
from ..utils.exceptions import ConfigurationError


class ParserRegistry:
    """
    Central registry for all available parsers.
    
    Usage:
        registry = ParserRegistry()
        registry.register(".csv", CSVParser)
        registry.register(".pdf", ResumeParser)
        
        parser = registry.get_parser(".pdf")
        fragments = parser.parse("resume.pdf")
    
    Design: Single responsibility — manage parser discovery and instantiation.
    """
    
    _parsers: Dict[str, Type[BaseParser]] = {}
    
    @classmethod
    def register(cls, format_name: str, parser_class: Type[BaseParser]) -> None:
        """
        Register a parser for a file format.
        
        Args:
            format_name: File extension or format (e.g., ".csv", ".pdf", ".json")
            parser_class: Parser class (not instance)
        
        Raises:
            ConfigurationError: If format already registered
        """
        format_name = format_name.lower()
        if format_name in cls._parsers:
            raise ConfigurationError(
                f"Parser for format '{format_name}' already registered: {cls._parsers[format_name]}"
            )
        cls._parsers[format_name] = parser_class
    
    @classmethod
    def get_parser(cls, format_name: str) -> BaseParser:
        """
        Get parser instance for a format.
        
        Args:
            format_name: File extension (e.g., ".csv", ".pdf")
        
        Returns:
            Instantiated parser
        
        Raises:
            ConfigurationError: If format not registered
        """
        format_name = format_name.lower()
        if format_name not in cls._parsers:
            raise ConfigurationError(
                f"No parser registered for format '{format_name}'. "
                f"Available formats: {list(cls._parsers.keys())}"
            )
        return cls._parsers[format_name]()
    
    @classmethod
    def get_parser_for_file(cls, file_path: str) -> BaseParser:
        """
        Get appropriate parser for a file (based on extension).
        
        Args:
            file_path: Path to file
        
        Returns:
            Instantiated parser
        
        Raises:
            ConfigurationError: If no parser for file extension
        """
        ext = Path(file_path).suffix.lower()
        return cls.get_parser(ext)
    
    @classmethod
    def list_supported_formats(cls) -> List[str]:
        """Get all registered formats."""
        return sorted(cls._parsers.keys())
    
    @classmethod
    def is_supported(cls, format_name: str) -> bool:
        """Check if format is registered."""
        return format_name.lower() in cls._parsers
    
    @classmethod
    def reset(cls) -> None:
        """Clear all registered parsers (useful for testing)."""
        cls._parsers.clear()
