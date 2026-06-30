"""
CSV Parser: Extract candidate data from CSV files.

Handles configurable field mapping from CSV columns to CandidateFragment fields.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import csv

from ..models import (
    CandidateFragment,
    ContactInformation,
    ExtractionMethod,
    ProvenanceRecord,
)
from ..utils.exceptions import ParsingError
from .base_parser import BaseParser


class CSVParser(BaseParser):
    """
    Parse candidate data from CSV files.
    
    Expects CSV with columns corresponding to candidate fields.
    Configurable field mapping allows different CSV layouts.
    
    Example CSV:
        id,first_name,last_name,email,phone,title,company,skills
        1,John,Doe,john@example.com,202-555-0173,Engineer,Google,Python;Java;AWS
        2,Jane,Smith,jane@example.com,415-555-0174,Manager,Facebook,Leadership;Agile
    """
    
    def __init__(self, field_mapping: Optional[Dict[str, str]] = None):
        """
        Initialize CSV parser.
        
        Args:
            field_mapping: Map CSV column names to CandidateFragment fields
                          e.g., {"first_name": "first_name", "email": "email"}
                          If None, uses direct column name matching.
        """
        self.field_mapping = field_mapping or {}
    
    @property
    def parser_type(self) -> str:
        return "CSVParser"
    
    @property
    def supported_formats(self) -> List[str]:
        return [".csv"]
    
    def parse(self, source_path: str) -> List[CandidateFragment]:
        """
        Parse CSV file and extract candidates.
        
        Args:
            source_path: Path to CSV file
        
        Returns:
            List of CandidateFragment objects
        
        Raises:
            ParsingError: If file cannot be read or parsed
        """
        try:
            fragments = []
            source_name = Path(source_path).name
            
            with open(source_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                if not reader.fieldnames:
                    raise ParsingError(f"CSV file is empty or has no headers: {source_path}")
                
                for row_num, row in enumerate(reader, start=2):  # Start at 2 (after header)
                    try:
                        fragment = self._parse_row(row, source_name)
                        if fragment:
                            fragments.append(fragment)
                    except Exception as e:
                        # Log but continue processing other rows
                        print(f"Warning: Failed to parse row {row_num}: {str(e)}")
                        continue
            
            return fragments
        
        except FileNotFoundError:
            raise ParsingError(f"CSV file not found: {source_path}")
        except csv.Error as e:
            raise ParsingError(f"CSV parsing error in {source_path}: {str(e)}")
        except Exception as e:
            raise ParsingError(f"Unexpected error parsing CSV {source_path}: {str(e)}")
    
    def _parse_row(self, row: Dict[str, str], source_name: str) -> Optional[CandidateFragment]:
        """
        Parse a single CSV row into CandidateFragment.
        
        Args:
            row: CSV row as dict {column: value}
            source_name: Source file name
        
        Returns:
            CandidateFragment or None if required fields missing
        """
        timestamp = datetime.now()
        provenance_records = {}
        
        # Helper to get value from row with field mapping
        def get_field(csv_col: str, fragment_field: str) -> tuple:
            """Get field value and create provenance record."""
            # Try mapped name first, then direct name
            mapped_col = self.field_mapping.get(csv_col, csv_col)
            value = row.get(mapped_col, '').strip()
            
            if value:
                prov = ProvenanceRecord(
                    source=source_name,
                    parser=self.parser_type,
                    field=fragment_field,
                    extraction_method=ExtractionMethod.DIRECT_MAPPING,
                    extraction_confidence=1.0,  # Direct CSV mapping = high confidence
                    raw_value=value,
                    timestamp=timestamp
                )
                provenance_records[fragment_field] = prov
                return value
            return None
        
        # Extract identity fields
        first_name = get_field("first_name", "first_name")
        last_name = get_field("last_name", "last_name")
        full_name = get_field("full_name", "full_name")
        candidate_id = get_field("candidate_id", "candidate_id")
        
        # Generate full_name if not provided
        if not full_name and first_name and last_name:
            full_name = f"{first_name} {last_name}"
            prov = ProvenanceRecord(
                source=source_name,
                parser=self.parser_type,
                field="full_name",
                extraction_method=ExtractionMethod.INFERRED,
                extraction_confidence=0.95,
                raw_value=full_name,
                timestamp=timestamp
            )
            provenance_records["full_name"] = prov
        
        # Require at least one name field
        if not (first_name or last_name or full_name):
            return None
        
        # Extract contact fields
        email = get_field("email", "email")
        phone = get_field("phone", "phone")
        linkedin_url = get_field("linkedin_url", "linkedin_url")
        github_url = get_field("github_url", "github_url")
        
        contact = None
        if email or phone or linkedin_url or github_url:
            contact = ContactInformation(
                email=email,
                phone=phone,
                linkedin_url=linkedin_url,
                github_url=github_url,
                _provenance={
                    k: provenance_records[k]
                    for k in ['email', 'phone', 'linkedin_url', 'github_url']
                    if k in provenance_records
                }
            )
        
        # Extract professional fields
        headline = get_field("headline", "headline")
        summary = get_field("summary", "summary")
        location = get_field("location", "location")
        
        # Create fragment
        fragment = CandidateFragment(
            source=source_name,
            parser_type=self.parser_type,
            extraction_timestamp=timestamp,
            extraction_confidence=0.85,  # CSV data is structured but may have errors
            
            candidate_id=candidate_id,
            first_name=first_name,
            last_name=last_name,
            full_name=full_name,
            
            contact=contact,
            headline=headline,
            summary=summary,
            location=location,
            
            _provenance=provenance_records
        )
        
        return fragment
