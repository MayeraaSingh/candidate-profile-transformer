"""
Abstract base class for all source parsers.

Every parser (CSV, PDF, JSON, etc.) must inherit from BaseParser
and implement the parse() method.

This enforces the contract: "Every parser outputs CandidateFragments."
"""

from abc import ABC, abstractmethod
from typing import List
from pathlib import Path

from ..models import CandidateFragment


class BaseParser(ABC):
    """
    Abstract base for all candidate data parsers.
    
    Design: Plugin architecture. Every new parser type inherits from this,
    implements parse(), and is registered with ParserRegistry.
    """
    
    @abstractmethod
    def parse(self, source_path: str) -> List[CandidateFragment]:
        """
        Parse source file(s) and extract candidate data.
        
        Args:
            source_path: Path to source file (CSV, PDF, JSON, etc.)
        
        Returns:
            List of CandidateFragment objects (one per candidate).
            May be empty if no candidates found.
        
        Raises:
            ParsingError: If file cannot be read or parsed.
        """
        pass
    
    @property
    @abstractmethod
    def parser_type(self) -> str:
        """
        Unique identifier for this parser.
        
        Returns:
            e.g., 'CSVParser', 'ResumeParser', 'JSONParser'
        """
        pass
    
    @property
    @abstractmethod
    def supported_formats(self) -> List[str]:
        """
        File extensions this parser supports.
        
        Returns:
            e.g., ['.csv'] or ['.pdf'] or ['.json']
        """
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(formats={self.supported_formats})"
