"""
Integration tests for the complete transformation pipeline.

Tests end-to-end workflows combining multiple components: parsing, normalization,
merging, projection, and validation.
"""

import pytest
import tempfile
import json
from pathlib import Path
from datetime import datetime, date

from src.models import CandidateFragment, ContactInformation, Skill, Experience, Education
from src.parsers import ParserRegistry, CSVParser
from src.normalizers import NormalizerRegistry
from src.merger import (
    CandidateMerger,
    StrategyRegistry,
    SourcePriorityStrategy,
    AgreementStrategy,
    ConfidenceCalculator,
)
from src.projector import ProjectionEngine
from src.validator import OutputValidator


class TestEndToEndPipeline:
    """Test complete transformation pipeline."""

    @pytest.fixture
    def temp_input_dir(self):
        """Create temporary input directory with test CSV."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test CSV
            csv_path = Path(tmpdir) / "candidates.csv"
            with open(csv_path, "w") as f:
                f.write("first_name,last_name,email,phone,headline,location,skills,years_experience\n")
                f.write("John,Doe,john@example.com,555-0173,Engineer,SF,Python;AWS,5\n")
                f.write("Jane,Smith,jane@example.com,555-0174,Manager,NYC,Leadership;SQL,8\n")

            yield Path(tmpdir)

    def test_full_pipeline_parse_merge_project_validate(self, temp_input_dir):
        """Test complete pipeline: parse -> merge -> project -> validate."""
        # Step 1: Parse
        parser_registry = ParserRegistry()
        parser = parser_registry.get_parser("csv")
        csv_file = list(temp_input_dir.glob("*.csv"))[0]
        fragments = parser.parse(str(csv_file))

        assert len(fragments) >= 2

        # Step 2: Merge
        strategy_registry = StrategyRegistry()
        strategy_registry.register_strategy("priority", SourcePriorityStrategy(["candidates.csv"]))
        strategy_registry.assign_strategy_to_field("email", "priority")

        merger = CandidateMerger(strategy_registry, ConfidenceCalculator())
        candidates = merger.merge(fragments)

        assert len(candidates) >= 2
        assert candidates[0].first_name in ["John", "Jane"]
        assert candidates[0].overall_confidence > 0

        # Step 3: Project
        projector = ProjectionEngine()
        projections = {}
        for proj_type in ["minimal", "standard", "detailed", "flat"]:
            projections[proj_type] = [projector.project(c, proj_type) for c in candidates]

        assert len(projections) == 4
        for proj_type, proj_data in projections.items():
            assert len(proj_data) >= 2

        # Step 4: Validate
        validator = OutputValidator()
        schemas_dir = Path(__file__).parent.parent / "schemas"

        schema_map = {
            "minimal": "candidate_minimal_v1",
            "standard": "candidate_standard_v1",
            "detailed": "candidate_detailed_v1",
            "flat": "candidate_flat_v1",
        }

        for proj_type, schema_name in schema_map.items():
            schema_path = schemas_dir / f"{schema_name}.json"
            if schema_path.exists():
                validator.load_schema_from_file(schema_name, str(schema_path))
                for proj_data in projections[proj_type]:
                    result = validator.validate(proj_data, schema_name)
                    assert result.is_valid

    def test_pipeline_with_conflicting_data(self):
        """Test pipeline handling of conflicting data from multiple sources."""
        # Create fragments with conflicting information
        fragment1 = CandidateFragment(
            source="source1.csv",
            parser_type="CSVParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.9,
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
            contact=ContactInformation(email="john@company.com"),
            headline="Senior Engineer",
        )

        fragment2 = CandidateFragment(
            source="source2.csv",
            parser_type="CSVParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.85,
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
            contact=ContactInformation(email="john@gmail.com"),  # Conflicting email
            headline="Lead Engineer",  # Conflicting headline
        )

        # Configure merge strategies
        strategy_registry = StrategyRegistry()
        strategy_registry.register_strategy("priority", SourcePriorityStrategy(["source1.csv", "source2.csv"]))
        strategy_registry.assign_strategy_to_field("email", "priority")
        strategy_registry.assign_strategy_to_field("headline", "highest_confidence")

        # Merge
        merger = CandidateMerger(strategy_registry, ConfidenceCalculator())
        merged = merger.merge([fragment1, fragment2])

        # Verify merge decisions
        assert merged.contact.email == "john@company.com"  # source1 has priority
        assert merged.overall_confidence > 0
        assert len(merged.merge_decisions) > 0

    def test_pipeline_skill_deduplication(self):
        """Test that skills are deduplicated during merge."""
        fragment1 = CandidateFragment(
            source="source1.csv",
            parser_type="CSVParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.85,
            first_name="Jane",
            last_name="Smith",
            full_name="Jane Smith",
            contact=ContactInformation(email="jane@example.com"),
            skills=[
                Skill(name="Python", endorsements_count=10),
                Skill(name="AWS", endorsements_count=5),
            ],
        )

        fragment2 = CandidateFragment(
            source="source2.csv",
            parser_type="CSVParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.80,
            first_name="Jane",
            last_name="Smith",
            full_name="Jane Smith",
            contact=ContactInformation(email="jane@example.com"),
            skills=[
                Skill(name="Python", endorsements_count=15),  # Duplicate
                Skill(name="Kubernetes", endorsements_count=8),
            ],
        )

        strategy_registry = StrategyRegistry()
        merger = CandidateMerger(strategy_registry, ConfidenceCalculator())
        merged = merger.merge([fragment1, fragment2])

        # Should have 3 unique skills (Python deduplicated)
        assert len(merged.skills) == 3
        python_skills = [s for s in merged.skills if s.name == "Python"]
        assert len(python_skills) == 1

    def test_pipeline_experience_deduplication(self):
        """Test that experience is deduplicated during merge."""
        exp1 = Experience(
            company="TechCorp",
            title="Engineer",
            start_date=date(2020, 1, 1),
            end_date=date(2022, 12, 31),
            duration_months=36,
        )

        exp2 = Experience(
            company="TechCorp",  # Same company
            title="Engineer",  # Same title
            start_date=date(2020, 1, 1),
            end_date=date(2022, 12, 31),
            duration_months=36,
        )

        fragment1 = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=ContactInformation(), experience=[exp1]
        )

        fragment2 = CandidateFragment(
            source="s2", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=ContactInformation(), experience=[exp2]
        )

        merger = CandidateMerger(StrategyRegistry(), ConfidenceCalculator())
        merged = merger.merge([fragment1, fragment2])

        # Should have 1 deduplicated experience
        assert len(merged.experience) == 1

    def test_pipeline_confidence_calculation(self):
        """Test confidence calculations throughout pipeline."""
        # Create fragments with different confidences
        fragment1 = CandidateFragment(
            source="resume.pdf",
            parser_type="ResumeParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.95,  # High confidence
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
            contact=ContactInformation(email="john@example.com"),
        )

        fragment2 = CandidateFragment(
            source="linkedin.json",
            parser_type="LinkedInParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.75,  # Lower confidence
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
            contact=ContactInformation(email="john@example.com"),
        )

        strategy_registry = StrategyRegistry()
        merger = CandidateMerger(strategy_registry, ConfidenceCalculator())
        merged = merger.merge([fragment1, fragment2])

        # Overall confidence should be weighted average
        assert 0.75 <= merged.overall_confidence <= 0.95
        assert merged.overall_confidence > 0.8  # Should be reasonable

    def test_pipeline_output_consistency(self):
        """Test that outputs are consistent across projections."""
        candidate = CandidateFragment(
            source="test.csv",
            parser_type="CSVParser",
            extraction_timestamp=datetime.now(),
            extraction_confidence=0.85,
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
            contact=ContactInformation(email="john@example.com", phone="+1-202-555-0173"),
            skills=[Skill(name="Python")],
            experience=[
                Experience(
                    company="TechCorp",
                    title="Engineer",
                    start_date=date(2020, 1, 1),
                    is_current=True,
                    duration_months=48,
                )
            ],
        )

        # Merge single fragment
        merger = CandidateMerger(StrategyRegistry(), ConfidenceCalculator())
        merged = merger.merge([candidate])

        # Project to all formats
        projector = ProjectionEngine()
        minimal = projector.project(merged, "minimal")
        standard = projector.project(merged, "standard")
        detailed = projector.project(merged, "detailed")
        flat = projector.project(merged, "flat")

        # All should have consistent core fields
        assert minimal["first_name"] == "John"
        assert standard["name"]["first"] == "John"
        assert detailed["name"]["first"] == "John"
        assert flat["first_name"] == "John"

        # All should have email
        assert minimal["email"] == "john@example.com"
        assert standard["contact"]["email"] == "john@example.com"
        assert detailed["contact"]["email"] == "john@example.com"
        assert flat["email"] == "john@example.com"


class TestNormalizationInPipeline:
    """Test normalization integration in pipeline."""

    def test_email_normalization_during_parse(self):
        """Email should be normalized during CSV parsing."""
        parser = CSVParser()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("first_name,last_name,email\n")
            f.write("John,Doe,JOHN@EXAMPLE.COM\n")
            f.flush()

            fragments = parser.parse(f.name)
            assert fragments[0].contact.email == "john@example.com"

            Path(f.name).unlink()

    def test_phone_normalization_during_merge(self):
        """Phone should be normalized during merge."""
        fragment1 = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=ContactInformation(phone="(202) 555-0173")
        )

        merger = CandidateMerger(StrategyRegistry(), ConfidenceCalculator())
        merged = merger.merge([fragment1])

        # Phone should be normalized to international format
        assert merged.contact.phone == "+1-202-555-0173"

    def test_name_normalization(self):
        """Names should be title-cased."""
        fragment = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="john", last_name="doe", full_name="john doe",
            contact=ContactInformation()
        )

        merger = CandidateMerger(StrategyRegistry(), ConfidenceCalculator())
        merged = merger.merge([fragment])

        # Names should be title-cased
        assert merged.first_name == "John"
        assert merged.last_name == "Doe"


class TestErrorHandlingInPipeline:
    """Test error handling throughout pipeline."""

    def test_pipeline_handles_invalid_csv(self):
        """Pipeline should handle invalid CSV gracefully."""
        parser = CSVParser()

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("invalid csv content\n")
            f.write("no, proper, columns, either\n")
            f.flush()

            try:
                fragments = parser.parse(f.name)
                # Should complete without exception
            except Exception as e:
                pytest.fail(f"Parser should handle invalid CSV: {e}")

            Path(f.name).unlink()

    def test_pipeline_handles_missing_required_fields(self):
        """Pipeline should handle fragments with missing fields."""
        fragment = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=ContactInformation()  # Email/phone optional
        )

        merger = CandidateMerger(StrategyRegistry(), ConfidenceCalculator())
        merged = merger.merge([fragment])

        assert merged.contact.email is None
        assert merged.overall_confidence > 0

    def test_pipeline_handles_empty_collections(self):
        """Pipeline should handle empty skills/experience/education."""
        fragment = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=ContactInformation(email="john@example.com"),
            skills=[],  # Empty
            experience=[],  # Empty
            education=[],  # Empty
        )

        merger = CandidateMerger(StrategyRegistry(), ConfidenceCalculator())
        merged = merger.merge([fragment])

        assert len(merged.skills) == 0
        assert len(merged.experience) == 0
        assert len(merged.education) == 0
