"""
Unit tests for the parsing engine.

Tests CSV parser, Resume parser, and parser registry with various input files.
"""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime
from src.parsers import CSVParser, ResumeParser, ParserRegistry


class TestCSVParser:
    """Test CSV parsing functionality."""

    def test_parse_valid_csv(self):
        """Parser should extract candidates from valid CSV."""
        parser = CSVParser()

        # Create temporary CSV file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("first_name,last_name,email,phone,headline,location,skills,years_experience\n")
            f.write("John,Doe,john@example.com,555-0173,Engineer,SF,Python;AWS,5\n")
            f.flush()

            fragments = parser.parse(f.name)

            assert len(fragments) == 1
            assert fragments[0].first_name == "John"
            assert fragments[0].last_name == "Doe"
            assert fragments[0].contact.email == "john@example.com"

            Path(f.name).unlink()

    def test_parse_multiple_candidates(self):
        """Parser should extract multiple candidates from CSV."""
        parser = CSVParser()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("first_name,last_name,email,phone,headline,location,skills,years_experience\n")
            f.write("John,Doe,john@example.com,555-0173,Engineer,SF,Python,5\n")
            f.write("Jane,Smith,jane@example.com,555-0174,Manager,NYC,Leadership,8\n")
            f.flush()

            fragments = parser.parse(f.name)

            assert len(fragments) == 2
            assert fragments[0].first_name == "John"
            assert fragments[1].first_name == "Jane"

            Path(f.name).unlink()

    def test_parse_csv_with_custom_mapping(self):
        """Parser should support custom field mapping."""
        custom_mapping = {
            "fname": "first_name",
            "lname": "last_name",
            "contact": "email",
        }
        parser = CSVParser(field_mapping=custom_mapping)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("fname,lname,contact\n")
            f.write("John,Doe,john@example.com\n")
            f.flush()

            fragments = parser.parse(f.name)

            assert len(fragments) == 1
            assert fragments[0].first_name == "John"
            assert fragments[0].last_name == "Doe"

            Path(f.name).unlink()

    def test_parse_csv_provenance_tracking(self):
        """Parser should track provenance for each field."""
        parser = CSVParser()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("first_name,last_name,email\n")
            f.write("John,Doe,john@example.com\n")
            f.flush()

            fragments = parser.parse(f.name)

            fragment = fragments[0]
            assert fragment.source == f.name
            assert fragment.parser_type == "CSVParser"
            assert fragment.extraction_confidence == 0.85

            Path(f.name).unlink()

    def test_parse_csv_empty_file(self):
        """Parser should handle empty CSV gracefully."""
        parser = CSVParser()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("first_name,last_name,email\n")
            f.flush()

            fragments = parser.parse(f.name)

            assert len(fragments) == 0

            Path(f.name).unlink()

    def test_parse_csv_missing_columns(self):
        """Parser should handle missing columns gracefully."""
        parser = CSVParser()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("first_name,last_name\n")
            f.write("John,Doe\n")
            f.flush()

            fragments = parser.parse(f.name)

            assert len(fragments) == 1
            assert fragments[0].first_name == "John"
            assert fragments[0].contact.email is None

            Path(f.name).unlink()


class TestResumeParser:
    """Test resume (PDF) parsing functionality."""

    def test_resume_parser_exists(self):
        """Resume parser should be instantiable."""
        parser = ResumeParser()
        assert parser is not None
        assert parser.parser_type == "ResumeParser"

    def test_resume_parser_supported_formats(self):
        """Resume parser should support PDF format."""
        parser = ResumeParser()
        assert "pdf" in parser.supported_formats or ".pdf" in parser.supported_formats


class TestParserRegistry:
    """Test parser registry."""

    def test_register_parser(self):
        """Registry should register new parsers."""
        registry = ParserRegistry()
        registry.register("test_format", CSVParser)
        assert registry.is_supported("test_format")

    def test_get_parser(self):
        """Registry should return registered parser."""
        registry = ParserRegistry()
        parser = registry.get_parser("csv")
        assert isinstance(parser, CSVParser)

    def test_unsupported_format(self):
        """Registry should handle unsupported formats."""
        registry = ParserRegistry()
        assert not registry.is_supported("xyz_format")

    def test_list_supported_formats(self):
        """Registry should list all supported formats."""
        registry = ParserRegistry()
        formats = registry.list_supported_formats()
        assert "csv" in formats
        assert "pdf" in formats

    def test_reset_registry(self):
        """Registry should be resettable."""
        registry = ParserRegistry()
        initial_count = len(registry.list_supported_formats())
        registry.register("temp_format", CSVParser)
        registry.reset()
        assert len(registry.list_supported_formats()) == 0

    def test_get_parser_for_file(self):
        """Registry should determine parser from file extension."""
        registry = ParserRegistry()
        parser = registry.get_parser_for_file("candidates.csv")
        assert isinstance(parser, CSVParser)

    def test_get_parser_for_pdf_file(self):
        """Registry should determine PDF parser from file extension."""
        registry = ParserRegistry()
        parser = registry.get_parser_for_file("resume.pdf")
        assert isinstance(parser, ResumeParser)

    def test_singleton_registry(self):
        """Parser registry should be a singleton."""
        ParserRegistry.reset()
        registry1 = ParserRegistry()
        registry1.register("test", CSVParser)

        registry2 = ParserRegistry()
        assert registry2.is_supported("test")
