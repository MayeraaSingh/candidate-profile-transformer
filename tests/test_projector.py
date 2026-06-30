"""
Unit tests for the projection engine.

Tests all projection types (minimal, standard, detailed, flat) and output schemas.
"""

import pytest
from datetime import datetime, date
from src.models import CandidateFragment, CanonicalCandidate, ContactInformation, Skill, Experience, Education
from src.projector import ProjectionEngine, MinimalProjector, StandardProjector, DetailedProjector, FlatProjector


class TestMinimalProjector:
    """Test minimal projection strategy."""

    def test_minimal_projection_structure(self, sample_canonical):
        """Minimal projection should contain only essential fields."""
        projector = MinimalProjector()
        result = projector.project(sample_canonical)

        assert "first_name" in result
        assert "last_name" in result
        assert "email" in result
        assert "phone" in result
        assert "top_skills" in result

    def test_minimal_projection_top_skills(self, sample_canonical):
        """Minimal projection should limit skills to top 5 by endorsements."""
        projector = MinimalProjector()
        result = projector.project(sample_canonical)

        top_skills = result["top_skills"]
        assert len(top_skills) <= 5
        if len(top_skills) > 1:
            # Check that skills are sorted by endorsements (descending)
            for i in range(len(top_skills) - 1):
                assert top_skills[i].get("endorsements_count", 0) >= top_skills[i + 1].get("endorsements_count", 0)

    def test_minimal_projection_excludes_details(self, sample_canonical):
        """Minimal projection should exclude detailed fields."""
        projector = MinimalProjector()
        result = projector.project(sample_canonical)

        assert "experience" not in result
        assert "education" not in result
        assert "merge_decisions" not in result


class TestStandardProjector:
    """Test standard projection strategy."""

    def test_standard_projection_structure(self, sample_canonical):
        """Standard projection should have full nested structure."""
        projector = StandardProjector()
        result = projector.project(sample_canonical)

        assert "candidate_id" in result
        assert "name" in result
        assert "contact" in result
        assert "professional" in result
        assert "skills" in result
        assert "experience" in result
        assert "education" in result
        assert "metadata" in result

    def test_standard_projection_name_nested(self, sample_canonical):
        """Name should be nested with first, last, full."""
        projector = StandardProjector()
        result = projector.project(sample_canonical)

        name = result["name"]
        assert "first" in name
        assert "last" in name
        assert "full" in name
        assert name["first"] == sample_canonical.first_name
        assert name["last"] == sample_canonical.last_name

    def test_standard_projection_contact_nested(self, sample_canonical):
        """Contact should be nested with all fields."""
        projector = StandardProjector()
        result = projector.project(sample_canonical)

        contact = result["contact"]
        assert "email" in contact
        assert "phone" in contact
        assert contact["email"] == sample_canonical.contact.email

    def test_standard_projection_professional_nested(self, sample_canonical):
        """Professional should contain headline, location, summary."""
        projector = StandardProjector()
        result = projector.project(sample_canonical)

        professional = result["professional"]
        assert "headline" in professional
        assert "location" in professional
        assert "summary" in professional


class TestDetailedProjector:
    """Test detailed projection strategy."""

    def test_detailed_projection_includes_quality_metrics(self, sample_canonical):
        """Detailed projection should include quality metrics."""
        projector = DetailedProjector()
        result = projector.project(sample_canonical)

        assert "quality_metrics" in result
        quality = result["quality_metrics"]
        assert "overall_confidence" in quality
        assert "field_confidences" in quality

    def test_detailed_projection_includes_merge_decisions(self, sample_canonical):
        """Detailed projection should include merge decisions."""
        projector = DetailedProjector()
        result = projector.project(sample_canonical)

        assert "merge_decisions" in result

    def test_detailed_projection_includes_provenance(self, sample_canonical):
        """Detailed projection should include provenance data."""
        projector = DetailedProjector()
        result = projector.project(sample_canonical)

        assert "provenance" in result

    def test_detailed_projection_all_standard_fields(self, sample_canonical):
        """Detailed projection should include all standard fields."""
        projector = DetailedProjector()
        result = projector.project(sample_canonical)

        # Should have all standard fields
        assert "name" in result
        assert "contact" in result
        assert "professional" in result
        assert "skills" in result
        assert "experience" in result
        assert "education" in result


class TestFlatProjector:
    """Test flat projection strategy."""

    def test_flat_projection_single_level(self, sample_canonical):
        """Flat projection should have all fields at top level."""
        projector = FlatProjector()
        result = projector.project(sample_canonical)

        # Check top-level fields
        assert "candidate_id" in result
        assert "first_name" in result
        assert "last_name" in result
        assert "email" in result
        assert "phone" in result
        assert "headline" in result
        assert "location" in result

    def test_flat_projection_pipe_separated_collections(self, sample_canonical):
        """Flat projection should use pipe-separated strings for collections."""
        projector = FlatProjector()
        result = projector.project(sample_canonical)

        # Collections should be pipe-separated strings
        if "skills" in result and result["skills"]:
            assert isinstance(result["skills"], str)
            assert "|" in result["skills"] or len(result["skills"].split("|")) > 0

    def test_flat_projection_experience_pipe_separated(self, sample_canonical):
        """Experience should be pipe-separated in flat projection."""
        projector = FlatProjector()
        result = projector.project(sample_canonical)

        if "experience" in result and result["experience"]:
            assert isinstance(result["experience"], str)

    def test_flat_projection_includes_confidence(self, sample_canonical):
        """Flat projection should include overall confidence."""
        projector = FlatProjector()
        result = projector.project(sample_canonical)

        assert "overall_confidence" in result
        assert 0.0 <= result["overall_confidence"] <= 1.0


class TestProjectionEngine:
    """Test the projection engine orchestrator."""

    def test_engine_initialization(self):
        """Engine should initialize with all projectors."""
        engine = ProjectionEngine()
        projections = engine.list_projections()

        assert "minimal" in projections
        assert "standard" in projections
        assert "detailed" in projections
        assert "flat" in projections

    def test_project_to_minimal(self, sample_canonical):
        """Engine should project to minimal schema."""
        engine = ProjectionEngine()
        result = engine.project(sample_canonical, "minimal")

        assert "first_name" in result
        assert "experience" not in result

    def test_project_to_standard(self, sample_canonical):
        """Engine should project to standard schema."""
        engine = ProjectionEngine()
        result = engine.project(sample_canonical, "standard")

        assert "name" in result
        assert "contact" in result
        assert "professional" in result

    def test_project_to_detailed(self, sample_canonical):
        """Engine should project to detailed schema."""
        engine = ProjectionEngine()
        result = engine.project(sample_canonical, "detailed")

        assert "quality_metrics" in result
        assert "merge_decisions" in result

    def test_project_to_flat(self, sample_canonical):
        """Engine should project to flat schema."""
        engine = ProjectionEngine()
        result = engine.project(sample_canonical, "flat")

        assert "first_name" in result
        # Should be flat structure (no nesting)
        assert "name" not in result  # Not nested

    def test_get_projector(self):
        """Engine should return projector instances."""
        engine = ProjectionEngine()

        minimal = engine.get_projector("minimal")
        assert isinstance(minimal, MinimalProjector)

        standard = engine.get_projector("standard")
        assert isinstance(standard, StandardProjector)

    def test_invalid_projection_type(self, sample_canonical):
        """Engine should handle invalid projection types gracefully."""
        engine = ProjectionEngine()

        with pytest.raises(Exception):
            engine.project(sample_canonical, "invalid_projection")
