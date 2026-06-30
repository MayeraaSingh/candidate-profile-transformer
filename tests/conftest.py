"""
Pytest configuration and shared fixtures for the test suite.
"""

import pytest
from datetime import datetime, date
from src.models import (
    ContactInformation,
    Skill,
    Experience,
    Education,
    CandidateFragment,
    CanonicalCandidate,
)


@pytest.fixture
def sample_contact():
    """Sample contact information."""
    return ContactInformation(
        email="john.doe@example.com",
        phone="+1-202-555-0173",
        linkedin_url="https://linkedin.com/in/johndoe",
        github_url="https://github.com/johndoe",
        website="https://johndoe.dev",
    )


@pytest.fixture
def sample_skills():
    """Sample skills list."""
    return [
        Skill(name="Python", proficiency="expert", years_of_experience=8, endorsements_count=47),
        Skill(name="AWS", proficiency="advanced", years_of_experience=5, endorsements_count=32),
        Skill(name="Kubernetes", proficiency="advanced", years_of_experience=3, endorsements_count=28),
        Skill(name="JavaScript", proficiency="intermediate", years_of_experience=6, endorsements_count=15),
    ]


@pytest.fixture
def sample_experience():
    """Sample experience."""
    return [
        Experience(
            company="TechCorp",
            title="Senior Software Engineer",
            location="San Francisco, CA",
            start_date=date(2022, 1, 15),
            is_current=True,
            duration_months=24,
        ),
        Experience(
            company="DevSystems Inc",
            title="Backend Engineer",
            location="Seattle, WA",
            start_date=date(2019, 6, 1),
            end_date=date(2021, 12, 31),
            duration_months=30,
        ),
    ]


@pytest.fixture
def sample_education():
    """Sample education."""
    return [
        Education(
            institution="UC Berkeley",
            degree="Bachelor of Science",
            field_of_study="Computer Science",
            graduation_date=date(2015, 5, 15),
            gpa=3.8,
        ),
    ]


@pytest.fixture
def sample_fragment(sample_contact, sample_skills, sample_experience):
    """Sample candidate fragment."""
    return CandidateFragment(
        source="test_source.csv",
        parser_type="TestParser",
        extraction_timestamp=datetime.now(),
        extraction_confidence=0.85,
        first_name="John",
        last_name="Doe",
        full_name="John Doe",
        contact=sample_contact,
        headline="Senior Software Engineer",
        location="San Francisco, CA",
        skills=sample_skills,
        experience=sample_experience,
    )


@pytest.fixture
def sample_canonical(sample_contact, sample_skills, sample_experience, sample_education):
    """Sample canonical candidate."""
    return CanonicalCandidate(
        candidate_id="john_doe_001",
        first_name="John",
        last_name="Doe",
        full_name="John Doe",
        contact=sample_contact,
        headline="Senior Software Engineer - Cloud Infrastructure",
        location="San Francisco, CA",
        skills=sample_skills,
        experience=sample_experience,
        education=sample_education,
        total_years_of_experience=8,
        overall_confidence=0.85,
        field_confidences={"first_name": 0.95, "email": 0.92, "skills": 0.85},
        merge_decisions=[],
        provenance={},
        created_at=datetime.now(),
        processed_at=datetime.now(),
    )
