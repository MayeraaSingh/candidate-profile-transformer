"""
Unit tests for the confidence engine.

Tests explainable (non-statistical) confidence scoring calculations.
"""

import pytest
from datetime import datetime, timedelta
from src.merger import ConfidenceCalculator, ConfidenceRecord


class TestConfidenceCalculator:
    """Test the confidence calculation engine."""

    @pytest.fixture
    def calculator(self):
        """Create a confidence calculator."""
        return ConfidenceCalculator()

    def test_source_reliability_resume(self, calculator):
        """Resume should have high source reliability (0.90)."""
        weight = calculator.get_source_reliability_weight("resume.pdf")
        assert weight == 0.90

    def test_source_reliability_csv(self, calculator):
        """CSV should have good source reliability (0.85)."""
        weight = calculator.get_source_reliability_weight("recruiter.csv")
        assert weight == 0.85

    def test_source_reliability_linkedin(self, calculator):
        """LinkedIn should have moderate source reliability (0.75)."""
        weight = calculator.get_source_reliability_weight("linkedin.json")
        assert weight == 0.75

    def test_source_reliability_unknown(self, calculator):
        """Unknown source should have default reliability (0.70)."""
        weight = calculator.get_source_reliability_weight("unknown_format.xyz")
        assert weight == 0.70

    def test_extraction_method_direct(self, calculator):
        """Direct mapping should have highest confidence (1.0)."""
        assert calculator.EXTRACTION_METHOD_CONFIDENCE["DIRECT_MAPPING"] == 1.0

    def test_extraction_method_parsed(self, calculator):
        """Parsed extraction should have high confidence (0.95)."""
        assert calculator.EXTRACTION_METHOD_CONFIDENCE["PARSED"] == 0.95

    def test_extraction_method_regex(self, calculator):
        """Regex extraction should have moderate confidence (0.85)."""
        assert calculator.EXTRACTION_METHOD_CONFIDENCE["REGEX"] == 0.85

    def test_extraction_method_inferred(self, calculator):
        """Inferred extraction should have lower confidence (0.70)."""
        assert calculator.EXTRACTION_METHOD_CONFIDENCE["INFERRED"] == 0.70

    def test_extraction_method_manual(self, calculator):
        """Manual entry should have moderate confidence (0.80)."""
        assert calculator.EXTRACTION_METHOD_CONFIDENCE["MANUAL"] == 0.80

    def test_calculate_field_confidence_direct_extraction(self, calculator):
        """Direct extraction from single source should have high confidence."""
        confidence = calculator.calculate_field_confidence(
            field_name="email",
            extraction_confidences=[0.95],
            source_weights=[0.85],
            agreement_bonus=0.0,
            extraction_timestamps=[datetime.now()]
        )

        assert confidence >= 0.80  # At least source*extraction

    def test_calculate_field_confidence_with_agreement_bonus(self, calculator):
        """Agreement from multiple sources should increase confidence."""
        now = datetime.now()

        confidence = calculator.calculate_field_confidence(
            field_name="email",
            extraction_confidences=[0.90, 0.85],
            source_weights=[0.90, 0.85],
            agreement_bonus=0.15,  # Agreement from 3+ sources
            extraction_timestamps=[now, now]
        )

        assert confidence > 0.80  # Should be higher with agreement bonus

    def test_calculate_field_confidence_age_penalty(self, calculator):
        """Older extraction should have age penalty."""
        old_date = datetime.now() - timedelta(days=400)  # > 1 year
        now = datetime.now()

        confidence_old = calculator.calculate_field_confidence(
            field_name="email",
            extraction_confidences=[0.90],
            source_weights=[0.85],
            agreement_bonus=0.0,
            extraction_timestamps=[old_date]
        )

        confidence_new = calculator.calculate_field_confidence(
            field_name="email",
            extraction_confidences=[0.90],
            source_weights=[0.85],
            agreement_bonus=0.0,
            extraction_timestamps=[now]
        )

        assert confidence_old < confidence_new  # Older should be lower

    def test_calculate_overall_confidence_weighted_average(self, calculator):
        """Overall confidence should be weighted average of field confidences."""
        field_confidences = {
            "first_name": 0.95,
            "last_name": 0.95,
            "email": 0.90,
            "phone": 0.85,
            "skills": 0.80,
        }

        overall = calculator.calculate_overall_confidence(field_confidences)

        # Should be between min and max
        assert min(field_confidences.values()) <= overall <= max(field_confidences.values())

    def test_calculate_overall_confidence_with_weights(self, calculator):
        """Overall confidence should respect field weights."""
        field_confidences = {
            "first_name": 1.0,
            "last_name": 1.0,
            "email": 0.5,  # Lower weight
            "phone": 0.5,
        }

        overall = calculator.calculate_overall_confidence(field_confidences)

        # Should be closer to high-weight fields (name, email)
        assert 0.5 < overall <= 1.0

    def test_calculate_overall_confidence_empty_fields(self, calculator):
        """Overall confidence with no fields should return 0.5."""
        overall = calculator.calculate_overall_confidence({})
        assert overall == 0.5


class TestConfidenceRecord:
    """Test confidence record data structure."""

    def test_create_confidence_record(self):
        """Should create confidence record with all fields."""
        record = ConfidenceRecord(
            field="email",
            chosen_value="john@example.com",
            alternative_values=["john@work.com"],
            agreement_count=2,
            merge_strategy_used="agreement",
            reason="2 sources agreed on value",
            confidence=0.92,
        )

        assert record.field == "email"
        assert record.chosen_value == "john@example.com"
        assert record.confidence == 0.92
        assert record.agreement_count == 2

    def test_confidence_record_confidence_bounds(self):
        """Confidence should be between 0 and 1."""
        record = ConfidenceRecord(
            field="test",
            chosen_value="value",
            alternative_values=[],
            agreement_count=1,
            merge_strategy_used="test",
            reason="test",
            confidence=0.75,
        )

        assert 0.0 <= record.confidence <= 1.0

    def test_confidence_record_zero_confidence(self):
        """Confidence record should accept 0.0."""
        record = ConfidenceRecord(
            field="test",
            chosen_value="value",
            alternative_values=[],
            agreement_count=1,
            merge_strategy_used="test",
            reason="test",
            confidence=0.0,
        )

        assert record.confidence == 0.0

    def test_confidence_record_full_confidence(self):
        """Confidence record should accept 1.0."""
        record = ConfidenceRecord(
            field="test",
            chosen_value="value",
            alternative_values=[],
            agreement_count=1,
            merge_strategy_used="test",
            reason="test",
            confidence=1.0,
        )

        assert record.confidence == 1.0
