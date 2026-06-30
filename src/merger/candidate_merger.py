"""
Candidate merger: Orchestrate merging of candidate fragments into canonical form.

Brings together:
- Merge strategies for conflict resolution
- Confidence calculation
- Provenance tracking
- Deduplication
"""

from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from collections import defaultdict

from ..models import (
    CandidateFragment,
    CanonicalCandidate,
    ContactInformation,
    Experience,
    Education,
    Skill,
    ExtractionMethod,
    ProvenanceRecord,
    ConfidenceRecord,
)
from ..utils.exceptions import MergeError
from .merge_strategy import MergeStrategy
from .strategy_registry import StrategyRegistry
from .confidence_engine import ConfidenceCalculator


class CandidateMerger:
    """
    Merge multiple CandidateFragments into single CanonicalCandidate.
    
    Process:
    1. Group fragments by field
    2. For each field with conflicts, apply merge strategy
    3. Calculate confidence for each decision
    4. Deduplicate collections (skills, experience, education)
    5. Create final CanonicalCandidate with full provenance
    
    Design: No data loss. Every decision documented with reasoning.
    """
    
    def __init__(self,
                 strategy_registry: StrategyRegistry,
                 confidence_calculator: ConfidenceCalculator = None):
        """
        Initialize merger.
        
        Args:
            strategy_registry: Registry with field → strategy mappings
            confidence_calculator: Calculator for confidence scores
        """
        self.strategy_registry = strategy_registry
        self.confidence_calc = confidence_calculator or ConfidenceCalculator()
    
    def merge(self, fragments: List[CandidateFragment]) -> CanonicalCandidate:
        """
        Merge fragments into canonical candidate.
        
        Args:
            fragments: List of CandidateFragment objects (from multiple sources)
        
        Returns:
            CanonicalCandidate with merged data, full provenance, and confidence scores
        
        Raises:
            MergeError: If merge fails or required fields missing
        """
        if not fragments:
            raise MergeError("Cannot merge empty fragment list")
        
        # Generate candidate ID if not provided
        candidate_id = self._generate_or_select_candidate_id(fragments)
        
        # Merge basic identity fields
        first_name, first_name_record = self._merge_field(fragments, "first_name")
        last_name, last_name_record = self._merge_field(fragments, "last_name")
        full_name, full_name_record = self._merge_field(fragments, "full_name")
        
        # Generate full_name if not provided
        if not full_name and first_name and last_name:
            full_name = f"{first_name} {last_name}"
            full_name_record = ConfidenceRecord(
                field="full_name",
                chosen_value=full_name,
                alternative_values={},
                agreement_count=1,
                merge_strategy_used="inferred",
                reason=f"Generated from first_name and last_name",
                confidence=0.95
            )
        
        # Validate required identity fields
        if not (first_name and last_name):
            raise MergeError(
                f"Cannot merge: missing required name fields. "
                f"Got first_name={first_name}, last_name={last_name}"
            )
        
        # Merge contact fields
        contact = self._merge_contact(fragments)
        if not contact:
            raise MergeError("Cannot merge: no contact information in any fragment")
        
        # Merge professional fields
        headline, headline_record = self._merge_field(fragments, "headline")
        location, location_record = self._merge_field(fragments, "location")
        
        # Merge collections (deduplicated)
        skills = self._merge_skills(fragments)
        experience = self._merge_experience(fragments)
        education = self._merge_education(fragments)
        
        # Calculate total years of experience
        total_years = self._calculate_total_years_experience(experience)
        
        # Build merge decisions list
        merge_decisions = [
            record for record in [first_name_record, last_name_record, full_name_record,
                                 headline_record, location_record]
            if record
        ]
        
        # Build provenance dict
        provenance = {}
        if first_name_record and first_name:
            provenance["first_name"] = ProvenanceRecord(
                source="merged",
                parser="CandidateMerger",
                field="first_name",
                extraction_method=ExtractionMethod.PARSED,
                extraction_confidence=0.95,
                raw_value=first_name,
                timestamp=datetime.now()
            )
        
        # Calculate field confidences
        field_confidences = {}
        if first_name_record:
            field_confidences["first_name"] = first_name_record.confidence
        if last_name_record:
            field_confidences["last_name"] = last_name_record.confidence
        if headline_record:
            field_confidences["headline"] = headline_record.confidence
        if location_record:
            field_confidences["location"] = location_record.confidence
        field_confidences["skills"] = 0.75 if skills else 0.0
        field_confidences["experience"] = 0.80 if experience else 0.0
        field_confidences["education"] = 0.80 if education else 0.0
        
        # Calculate overall confidence directly from field confidences
        # Weight fields by importance
        field_weights = {
            'first_name': 1.5,
            'last_name': 1.5,
            'email': 1.5,
            'phone': 1.2,
            'headline': 0.8,
            'location': 0.7,
            'skills': 1.0,
            'experience': 1.0,
            'education': 0.9,
        }
        
        total_weight = 0.0
        weighted_confidence = 0.0
        
        for field_name, field_conf in field_confidences.items():
            weight = field_weights.get(field_name, 1.0)
            weighted_confidence += field_conf * weight
            total_weight += weight
        
        overall_confidence = weighted_confidence / total_weight if total_weight > 0 else 0.5
        overall_confidence = round(min(1.0, max(0.0, overall_confidence)), 3)
        
        # Create canonical candidate
        now = datetime.now()
        candidate = CanonicalCandidate(
            candidate_id=candidate_id,
            first_name=first_name,
            last_name=last_name,
            full_name=full_name,
            contact=contact,
            headline=headline,
            location=location,
            skills=skills,
            experience=experience,
            education=education,
            total_years_of_experience=total_years,
            overall_confidence=overall_confidence,
            field_confidences=field_confidences,
            merge_decisions=merge_decisions,
            provenance=provenance,
            created_at=now,
            processed_at=now,
        )
        
        return candidate
    
    def _generate_or_select_candidate_id(self, fragments: List[CandidateFragment]) -> str:
        """Generate or select candidate ID."""
        # Prefer non-null ID from fragments
        for fragment in fragments:
            if fragment.candidate_id:
                return fragment.candidate_id
        
        # Generate from timestamp + first/last name
        first_name = next((f.first_name for f in fragments if f.first_name), "Unknown")
        last_name = next((f.last_name for f in fragments if f.last_name), "Unknown")
        timestamp = int(datetime.now().timestamp())
        
        candidate_id = f"{first_name.lower()}_{last_name.lower()}_{timestamp}"
        return candidate_id
    
    def _merge_field(self,
                    fragments: List[CandidateFragment],
                    field_name: str) -> Tuple[Optional[Any], Optional[ConfidenceRecord]]:
        """
        Merge a simple scalar field using registered strategy.
        
        Returns: (merged_value, merge_decision_record)
        """
        # Collect values from fragments
        values = {}
        for fragment in fragments:
            value = getattr(fragment, field_name, None)
            if value:
                # Get confidence from fragment's provenance if available
                prov = None
                if fragment._provenance and field_name in fragment._provenance:
                    prov = fragment._provenance[field_name]
                
                confidence = prov.extraction_confidence if prov else 0.8
                values[fragment.source] = (value, confidence)
        
        if not values:
            return None, None
        
        if len(values) == 1:
            # Only one source, no merge needed
            source, (value, confidence) = list(values.items())[0]
            record = ConfidenceRecord(
                field=field_name,
                chosen_value=value,
                alternative_values={},
                agreement_count=1,
                merge_strategy_used="single_source",
                reason=f"Only source: {source}",
                confidence=confidence
            )
            return value, record
        
        # Multiple sources: apply merge strategy
        try:
            strategy = self.strategy_registry.get_strategy(field_name)
            chosen_value, merge_record = strategy.resolve(field_name, values, fragments)
            return chosen_value, merge_record
        except Exception as e:
            raise MergeError(f"Failed to merge field '{field_name}': {str(e)}")
    
    def _merge_contact(self, fragments: List[CandidateFragment]) -> Optional[ContactInformation]:
        """Merge contact information from fragments."""
        emails = []
        phones = []
        linkedin_urls = []
        github_urls = []
        
        for fragment in fragments:
            if fragment.contact:
                if fragment.contact.email and fragment.contact.email not in emails:
                    emails.append(fragment.contact.email)
                if fragment.contact.phone and fragment.contact.phone not in phones:
                    phones.append(fragment.contact.phone)
                if fragment.contact.linkedin_url and fragment.contact.linkedin_url not in linkedin_urls:
                    linkedin_urls.append(fragment.contact.linkedin_url)
                if fragment.contact.github_url and fragment.contact.github_url not in github_urls:
                    github_urls.append(fragment.contact.github_url)
        
        # Prefer first (highest priority) value for each field
        contact = ContactInformation(
            email=emails[0] if emails else None,
            phone=phones[0] if phones else None,
            linkedin_url=linkedin_urls[0] if linkedin_urls else None,
            github_url=github_urls[0] if github_urls else None,
        )
        
        return contact if (contact.email or contact.phone) else None
    
    def _merge_skills(self, fragments: List[CandidateFragment]) -> List[Skill]:
        """
        Merge skills from fragments, deduplicating by name.
        """
        skills_by_name: Dict[str, Skill] = {}
        
        for fragment in fragments:
            for skill in fragment.skills:
                name_lower = skill.name.lower()
                
                if name_lower not in skills_by_name:
                    skills_by_name[name_lower] = skill
                else:
                    # Merge with existing skill
                    existing = skills_by_name[name_lower]
                    
                    # Take highest proficiency
                    if skill.proficiency and not existing.proficiency:
                        existing.proficiency = skill.proficiency
                    elif skill.proficiency and existing.proficiency:
                        # Both have proficiency, keep highest
                        proficiency_rank = {"beginner": 0, "intermediate": 1, "advanced": 2, "expert": 3}
                        if proficiency_rank.get(str(skill.proficiency), 0) > proficiency_rank.get(str(existing.proficiency), 0):
                            existing.proficiency = skill.proficiency
                    
                    # Combine years of experience
                    if skill.years_of_experience and existing.years_of_experience:
                        existing.years_of_experience = max(
                            skill.years_of_experience,
                            existing.years_of_experience
                        )
                    elif skill.years_of_experience:
                        existing.years_of_experience = skill.years_of_experience
        
        return list(skills_by_name.values())
    
    def _merge_experience(self, fragments: List[CandidateFragment]) -> List[Experience]:
        """
        Merge work experience from fragments, deduplicating by company+title.
        """
        experiences_by_key: Dict[str, Experience] = {}
        
        for fragment in fragments:
            for exp in fragment.experience:
                key = f"{exp.company.lower()}_{exp.title.lower()}"
                
                if key not in experiences_by_key:
                    experiences_by_key[key] = exp
                else:
                    # Merge with existing experience
                    existing = experiences_by_key[key]
                    
                    # Keep most detailed entry
                    if exp.description and not existing.description:
                        existing.description = exp.description
                    
                    # Combine date ranges
                    if exp.start_date and existing.start_date:
                        existing.start_date = min(exp.start_date, existing.start_date)
                    elif exp.start_date:
                        existing.start_date = exp.start_date
                    
                    if exp.end_date and existing.end_date:
                        existing.end_date = max(exp.end_date, existing.end_date)
                    elif exp.end_date:
                        existing.end_date = exp.end_date
        
        return list(experiences_by_key.values())
    
    def _merge_education(self, fragments: List[CandidateFragment]) -> List[Education]:
        """
        Merge education from fragments, deduplicating by institution+degree.
        """
        education_by_key: Dict[str, Education] = {}
        
        for fragment in fragments:
            for edu in fragment.education:
                key = f"{edu.institution.lower()}_{edu.degree or ''.lower()}"
                
                if key not in education_by_key:
                    education_by_key[key] = edu
                else:
                    # Merge with existing education
                    existing = education_by_key[key]
                    
                    # Combine date ranges
                    if edu.start_date and existing.start_date:
                        existing.start_date = min(edu.start_date, existing.start_date)
                    elif edu.start_date:
                        existing.start_date = edu.start_date
                    
                    if edu.end_date and existing.end_date:
                        existing.end_date = max(edu.end_date, existing.end_date)
                    elif edu.end_date:
                        existing.end_date = edu.end_date
                    
                    # Fill in missing fields
                    if edu.gpa and not existing.gpa:
                        existing.gpa = edu.gpa
                    if edu.field_of_study and not existing.field_of_study:
                        existing.field_of_study = edu.field_of_study
        
        return list(education_by_key.values())
    
    def _calculate_total_years_experience(self, experience: List[Experience]) -> Optional[float]:
        """Calculate total years of work experience from entries."""
        if not experience:
            return None
        
        total_months = 0
        
        for exp in experience:
            if exp.duration_months:
                total_months += exp.duration_months
            elif exp.start_date and exp.end_date:
                delta = exp.end_date - exp.start_date
                total_months += delta.days / 30.0
        
        total_years = total_months / 12.0 if total_months > 0 else None
        return round(total_years, 1) if total_years else None
