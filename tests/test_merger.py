"""
Unit tests for the merge engine.

Tests all merge strategies, confidence calculations, and conflict resolution.
"""

import pytest
from datetime import datetime, date
from src.models import CandidateFragment, Skill, ContactInformation, Experience
from src.merger import (
    SourcePriorityStrategy,
    AgreementStrategy,
    HighestConfidenceStrategy,
    RecencyStrategy,
    CompositeStrategy,
    StrategyRegistry,
    ConfidenceCalculator,
    CandidateMerger,
)


class TestSourcePriorityStrategy:
    """Test source priority merge strategy."""

    def test_source_priority_selection(self):
        """Strategy should prioritize by source order."""
        strategy = SourcePriorityStrategy(["source1.csv", "source2.csv", "source3.csv"])

        values = ["value3", "value1", "value2"]
        fragments = [
            CandidateFragment(source="source3.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.9, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="source1.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.9, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="source2.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.9, first_name="", last_name="", full_name="", contact=ContactInformation()),
        ]

        result, confidence_record = strategy.resolve("test_field", values, fragments)

        assert result == "value1"  # source1.csv has highest priority
        assert confidence_record.confidence > 0.9

    def test_source_priority_missing_source(self):
        """Strategy should handle sources not in priority list."""
        strategy = SourcePriorityStrategy(["source1.csv", "source2.csv"])

        values = ["value3", "value1"]
        fragments = [
            CandidateFragment(source="unknown_source.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.9, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="source1.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.9, first_name="", last_name="", full_name="", contact=ContactInformation()),
        ]

        result, confidence_record = strategy.resolve("test_field", values, fragments)

        assert result == "value1"  # source1.csv is in priority list


class TestAgreementStrategy:
    """Test agreement-based merge strategy."""

    def test_agreement_two_sources(self):
        """Strategy should award bonus for 2-source agreement."""
        strategy = AgreementStrategy()

        values = ["same_value", "same_value", "different_value"]
        fragments = [
            CandidateFragment(source="s1.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.8, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s2.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.8, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s3.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.8, first_name="", last_name="", full_name="", contact=ContactInformation()),
        ]

        result, confidence_record = strategy.resolve("test_field", values, fragments)

        assert result == "same_value"
        assert confidence_record.agreement_count >= 2
        assert confidence_record.confidence > 0.8  # Bonus applied

    def test_agreement_all_sources(self):
        """Strategy should award larger bonus for 3+-source agreement."""
        strategy = AgreementStrategy()

        values = ["same", "same", "same"]
        fragments = [
            CandidateFragment(source="s1.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.7, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s2.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.7, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s3.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.7, first_name="", last_name="", full_name="", contact=ContactInformation()),
        ]

        result, confidence_record = strategy.resolve("test_field", values, fragments)

        assert result == "same"
        assert confidence_record.agreement_count == 3


class TestHighestConfidenceStrategy:
    """Test highest confidence merge strategy."""

    def test_highest_confidence_selection(self):
        """Strategy should select highest confidence value."""
        strategy = HighestConfidenceStrategy()

        values = ["low_conf", "high_conf", "medium_conf"]
        fragments = [
            CandidateFragment(source="s1.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.5, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s2.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.95, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s3.csv", parser_type="P", extraction_timestamp=datetime.now(),
                            extraction_confidence=0.7, first_name="", last_name="", full_name="", contact=ContactInformation()),
        ]

        result, confidence_record = strategy.resolve("test_field", values, fragments)

        assert result == "high_conf"
        assert confidence_record.confidence == 0.95


class TestRecencyStrategy:
    """Test recency-based merge strategy."""

    def test_recency_recent_preferred(self):
        """Strategy should prefer more recent extractions."""
        strategy = RecencyStrategy()

        values = ["old_value", "new_value"]
        old_time = datetime(2023, 1, 1)
        new_time = datetime(2024, 6, 30)

        fragments = [
            CandidateFragment(source="s1.csv", parser_type="P", extraction_timestamp=old_time,
                            extraction_confidence=0.8, first_name="", last_name="", full_name="", contact=ContactInformation()),
            CandidateFragment(source="s2.csv", parser_type="P", extraction_timestamp=new_time,
                            extraction_confidence=0.8, first_name="", last_name="", full_name="", contact=ContactInformation()),
        ]

        result, confidence_record = strategy.resolve("test_field", values, fragments)

        assert result == "new_value"


class TestStrategyRegistry:
    """Test merge strategy registry."""

    def test_register_strategy(self):
        """Registry should register new strategies."""
        registry = StrategyRegistry()
        strategy = SourcePriorityStrategy(["test"])
        registry.register_strategy("test_strategy", strategy)

        retrieved = registry.get_strategy("test_field")
        assert retrieved is not None

    def test_assign_strategy_to_field(self):
        """Registry should assign strategies to fields."""
        registry = StrategyRegistry()
        strategy1 = SourcePriorityStrategy(["test"])
        strategy2 = AgreementStrategy()

        registry.register_strategy("priority", strategy1)
        registry.register_strategy("agreement", strategy2)

        registry.assign_strategy_to_field("name", "priority")
        registry.assign_strategy_to_field("skills", "agreement")

        assert registry.get_strategy("name") is strategy1
        assert registry.get_strategy("skills") is strategy2

    def test_list_field_assignments(self):
        """Registry should list all field-to-strategy assignments."""
        registry = StrategyRegistry()
        strategy = SourcePriorityStrategy(["test"])
        registry.register_strategy("priority", strategy)

        registry.assign_strategy_to_field("email", "priority")
        registry.assign_strategy_to_field("phone", "priority")

        assignments = registry.list_field_assignments()
        assert "email" in assignments
        assert "phone" in assignments


class TestConfidenceCalculator:
    """Test confidence calculation engine."""

    def test_source_reliability_weights(self):
        """Calculator should apply source reliability weights."""
        calc = ConfidenceCalculator()

        # Resume should have high reliability
        resume_weight = calc.get_source_reliability_weight("resume.pdf")
        assert resume_weight == 0.90

        # CSV should have good reliability
        csv_weight = calc.get_source_reliability_weight("data.csv")
        assert csv_weight == 0.85

        # LinkedIn should have lower reliability
        linkedin_weight = calc.get_source_reliability_weight("linkedin.json")
        assert linkedin_weight == 0.75

    def test_extraction_method_confidence(self):
        """Calculator should score extraction methods correctly."""
        calc = ConfidenceCalculator()

        assert calc.EXTRACTION_METHOD_CONFIDENCE["DIRECT_MAPPING"] == 1.0
        assert calc.EXTRACTION_METHOD_CONFIDENCE["PARSED"] == 0.95
        assert calc.EXTRACTION_METHOD_CONFIDENCE["REGEX"] == 0.85
        assert calc.EXTRACTION_METHOD_CONFIDENCE["INFERRED"] == 0.70


class TestCandidateMerger:
    """Test the main merger orchestrator."""

    def test_merge_simple_fragments(self, sample_contact):
        """Merger should combine simple fragments."""
        registry = StrategyRegistry()
        registry.register_strategy("priority", SourcePriorityStrategy(["s1", "s2"]))
        registry.assign_strategy_to_field("email", "priority")

        merger = CandidateMerger(registry, ConfidenceCalculator())

        fragment1 = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.9, first_name="John", last_name="Doe", full_name="John Doe",
            contact=sample_contact
        )
        fragment2 = CandidateFragment(
            source="s2", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=sample_contact
        )

        merged = merger.merge([fragment1, fragment2])

        assert merged.first_name == "John"
        assert merged.last_name == "Doe"
        assert merged.overall_confidence > 0

    def test_merge_with_conflicting_emails(self, sample_contact):
        """Merger should resolve email conflicts using strategy."""
        registry = StrategyRegistry()
        registry.register_strategy("priority", SourcePriorityStrategy(["primary", "secondary"]))
        registry.assign_strategy_to_field("email", "priority")

        merger = CandidateMerger(registry, ConfidenceCalculator())

        contact1 = ContactInformation(email="john@primary.com")
        contact2 = ContactInformation(email="john@secondary.com")

        fragment1 = CandidateFragment(
            source="primary", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.9, first_name="John", last_name="Doe", full_name="John Doe",
            contact=contact1
        )
        fragment2 = CandidateFragment(
            source="secondary", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="John", last_name="Doe", full_name="John Doe",
            contact=contact2
        )

        merged = merger.merge([fragment1, fragment2])

        assert merged.contact.email == "john@primary.com"

    def test_merge_skill_deduplication(self):
        """Merger should deduplicate skills by name."""
        registry = StrategyRegistry()
        registry.register_strategy("agreement", AgreementStrategy())
        registry.assign_strategy_to_field("skills", "agreement")

        merger = CandidateMerger(registry, ConfidenceCalculator())

        skills1 = [Skill(name="Python", endorsements_count=10)]
        skills2 = [Skill(name="Python", endorsements_count=15)]

        fragment1 = CandidateFragment(
            source="s1", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.9, first_name="Jane", last_name="Smith", full_name="Jane Smith",
            contact=ContactInformation(email="jane@test.com"), skills=skills1
        )
        fragment2 = CandidateFragment(
            source="s2", parser_type="P", extraction_timestamp=datetime.now(),
            extraction_confidence=0.85, first_name="Jane", last_name="Smith", full_name="Jane Smith",
            contact=ContactInformation(email="jane@test.com"), skills=skills2
        )

        merged = merger.merge([fragment1, fragment2])

        python_skills = [s for s in merged.skills if s.name == "Python"]
        assert len(python_skills) == 1
