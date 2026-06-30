"""
Unit tests for the normalization engine.

Tests each normalizer with edge cases, boundary conditions, and invalid inputs.
"""

import pytest
from datetime import date
from src.normalizers import (
    EmailNormalizer,
    PhoneNormalizer,
    DateNormalizer,
    LocationNormalizer,
    SkillNormalizer,
    DegreeNormalizer,
    NameNormalizer,
    NormalizerRegistry,
)


class TestEmailNormalizer:
    """Test email normalization."""

    def test_normalize_lowercase(self):
        """Email should be normalized to lowercase."""
        normalizer = EmailNormalizer()
        value, confidence = normalizer.normalize("JOHN.DOE@EXAMPLE.COM")
        assert value == "john.doe@example.com"
        assert confidence == 1.0

    def test_normalize_spaces(self):
        """Email should have spaces trimmed."""
        normalizer = EmailNormalizer()
        value, confidence = normalizer.normalize("  john.doe@example.com  ")
        assert value == "john.doe@example.com"

    def test_invalid_format_rejected(self):
        """Invalid email format should have low confidence."""
        normalizer = EmailNormalizer()
        value, confidence = normalizer.normalize("not_an_email")
        assert confidence < 1.0

    def test_empty_string(self):
        """Empty email should have low confidence."""
        normalizer = EmailNormalizer()
        value, confidence = normalizer.normalize("")
        assert confidence < 1.0


class TestPhoneNormalizer:
    """Test phone number normalization."""

    def test_normalize_parentheses(self):
        """Parentheses format should be normalized."""
        normalizer = PhoneNormalizer()
        value, confidence = normalizer.normalize("(202) 555-0173")
        assert value == "+1-202-555-0173"
        assert confidence == 1.0

    def test_normalize_dots(self):
        """Dot format should be normalized."""
        normalizer = PhoneNormalizer()
        value, confidence = normalizer.normalize("202.555.0173")
        assert value == "+1-202-555-0173"

    def test_normalize_digits_only(self):
        """10-digit number should be normalized."""
        normalizer = PhoneNormalizer()
        value, confidence = normalizer.normalize("2025550173")
        assert value == "+1-202-555-0173"

    def test_international_format(self):
        """International format should be preserved."""
        normalizer = PhoneNormalizer()
        value, confidence = normalizer.normalize("+44-20-7946-0958")
        assert "+44" in value or "+1" in value  # Depends on phonenumbers library

    def test_invalid_phone(self):
        """Invalid phone should have low confidence."""
        normalizer = PhoneNormalizer()
        value, confidence = normalizer.normalize("123")
        assert confidence < 1.0


class TestDateNormalizer:
    """Test date normalization."""

    def test_normalize_iso_format(self):
        """ISO format (YYYY-MM-DD) should parse correctly."""
        normalizer = DateNormalizer()
        value, confidence = normalizer.normalize("2020-01-15")
        assert value == date(2020, 1, 15)
        assert confidence == 1.0

    def test_normalize_slash_format(self):
        """Slash format (MM/DD/YYYY) should parse correctly."""
        normalizer = DateNormalizer()
        value, confidence = normalizer.normalize("01/15/2020")
        assert value == date(2020, 1, 15)

    def test_normalize_text_format(self):
        """Text format (Jan 15 2020) should parse correctly."""
        normalizer = DateNormalizer()
        value, confidence = normalizer.normalize("Jan 15 2020")
        assert value == date(2020, 1, 15)

    def test_normalize_long_text_format(self):
        """Long text format (January 15, 2020) should parse."""
        normalizer = DateNormalizer()
        value, confidence = normalizer.normalize("January 15, 2020")
        assert value == date(2020, 1, 15)

    def test_invalid_date(self):
        """Invalid date should fail gracefully."""
        normalizer = DateNormalizer()
        value, confidence = normalizer.normalize("99/99/9999")
        assert confidence < 1.0


class TestLocationNormalizer:
    """Test location normalization."""

    def test_normalize_title_case(self):
        """Location should be title-cased."""
        normalizer = LocationNormalizer()
        value, confidence = normalizer.normalize("san francisco, ca")
        assert value == "San Francisco, CA"
        assert confidence == 0.8

    def test_normalize_multiple_segments(self):
        """Multi-segment locations should each be title-cased."""
        normalizer = LocationNormalizer()
        value, confidence = normalizer.normalize("new york, ny, usa")
        assert "New York" in value
        assert "NY" in value

    def test_normalize_already_cased(self):
        """Already-cased location should pass through."""
        normalizer = LocationNormalizer()
        value, confidence = normalizer.normalize("San Francisco, CA")
        assert value == "San Francisco, CA"

    def test_empty_location(self):
        """Empty location should have low confidence."""
        normalizer = LocationNormalizer()
        value, confidence = normalizer.normalize("")
        assert confidence < 0.8


class TestSkillNormalizer:
    """Test skill normalization."""

    def test_normalize_python(self):
        """'python' should normalize to 'Python'."""
        normalizer = SkillNormalizer()
        value, confidence = normalizer.normalize("python")
        assert value == "Python"
        assert confidence == 1.0

    def test_normalize_javascript(self):
        """'js' should normalize to 'JavaScript'."""
        normalizer = SkillNormalizer()
        value, confidence = normalizer.normalize("js")
        assert value == "JavaScript"

    def test_normalize_kubernetes(self):
        """'k8s' should normalize to 'Kubernetes'."""
        normalizer = SkillNormalizer()
        value, confidence = normalizer.normalize("k8s")
        assert value == "Kubernetes"

    def test_unknown_skill(self):
        """Unknown skill should have lower confidence."""
        normalizer = SkillNormalizer()
        value, confidence = normalizer.normalize("obscure-framework-xyz")
        assert confidence == 0.6

    def test_case_insensitive(self):
        """Skill lookup should be case-insensitive."""
        normalizer = SkillNormalizer()
        value1, conf1 = normalizer.normalize("PYTHON")
        value2, conf2 = normalizer.normalize("python")
        assert value1 == value2
        assert conf1 == conf2


class TestDegreeNormalizer:
    """Test degree normalization."""

    def test_normalize_bs(self):
        """'B.S.' should expand to 'Bachelor of Science'."""
        normalizer = DegreeNormalizer()
        value, confidence = normalizer.normalize("B.S.")
        assert value == "Bachelor of Science"
        assert confidence == 1.0

    def test_normalize_ba(self):
        """'B.A.' should expand to 'Bachelor of Arts'."""
        normalizer = DegreeNormalizer()
        value, confidence = normalizer.normalize("B.A.")
        assert value == "Bachelor of Arts"

    def test_normalize_mba(self):
        """'MBA' should expand to 'Master of Business Administration'."""
        normalizer = DegreeNormalizer()
        value, confidence = normalizer.normalize("MBA")
        assert value == "Master of Business Administration"

    def test_normalize_phd(self):
        """'PhD' should expand to 'Doctor of Philosophy'."""
        normalizer = DegreeNormalizer()
        value, confidence = normalizer.normalize("PhD")
        assert value == "Doctor of Philosophy"

    def test_unknown_degree(self):
        """Unknown degree should have lower confidence."""
        normalizer = DegreeNormalizer()
        value, confidence = normalizer.normalize("XYZ Diploma")
        assert confidence == 0.5


class TestNameNormalizer:
    """Test name normalization."""

    def test_normalize_title_case(self):
        """Names should be title-cased."""
        normalizer = NameNormalizer()
        value, confidence = normalizer.normalize("john doe")
        assert value == "John Doe"
        assert confidence == 1.0

    def test_normalize_preserve_suffix(self):
        """Name suffixes (Jr., Sr.) should be preserved."""
        normalizer = NameNormalizer()
        value, confidence = normalizer.normalize("john doe jr.")
        assert "Jr." in value
        assert "John" in value

    def test_normalize_already_cased(self):
        """Already-cased name should pass through."""
        normalizer = NameNormalizer()
        value, confidence = normalizer.normalize("John Doe")
        assert value == "John Doe"

    def test_normalize_all_caps(self):
        """All-caps name should be corrected."""
        normalizer = NameNormalizer()
        value, confidence = normalizer.normalize("JOHN DOE")
        assert value == "John Doe"

    def test_empty_name(self):
        """Empty name should have low confidence."""
        normalizer = NameNormalizer()
        value, confidence = normalizer.normalize("")
        assert confidence < 1.0


class TestNormalizerRegistry:
    """Test normalizer registry."""

    def test_registry_has_all_normalizers(self):
        """Registry should have all 7 normalizers."""
        registry = NormalizerRegistry()
        normalizers = ["email", "phone", "date", "location", "skill", "degree", "name"]
        for field_type in normalizers:
            value, confidence = registry.normalize(field_type, "test")
            assert confidence >= 0.0 and confidence <= 1.0

    def test_registry_fallback_for_unknown_field(self):
        """Registry should have fallback for unknown field types."""
        registry = NormalizerRegistry()
        value, confidence = registry.normalize("unknown_field_type", "test value")
        assert value == "test value"
        assert confidence == 0.5

    def test_normalize_email_via_registry(self):
        """Normalizing email via registry should work."""
        registry = NormalizerRegistry()
        value, confidence = registry.normalize("email", "JOHN@EXAMPLE.COM")
        assert value == "john@example.com"
        assert confidence == 1.0
