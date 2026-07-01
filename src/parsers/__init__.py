"""
Parsers package: Plugin architecture for source data parsers.

All parsers inherit from BaseParser and register with ParserRegistry.
"""

from .base_parser import BaseParser
from .parser_registry import ParserRegistry
from .csv_parser import CSVParser
from .resume_parser import ResumeParser
from .text_parser import PlainTextParser

__all__ = [
    "BaseParser",
    "ParserRegistry",
    "CSVParser",
    "ResumeParser",
    "PlainTextParser",
]
