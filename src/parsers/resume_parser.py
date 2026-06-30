"""
Resume PDF Parser: Extract candidate data from PDF resume files.

Uses pdfplumber to extract text and pattern matching to identify fields.
"""

from typing import List, Optional, Tuple
from datetime import datetime
from pathlib import Path
import re
import pdfplumber

from ..models import (
    CandidateFragment,
    ContactInformation,
    Experience,
    Education,
    Skill,
    ExtractionMethod,
    ProvenanceRecord,
)
from ..utils.exceptions import ParsingError
from .base_parser import BaseParser


class ResumeParser(BaseParser):
    """
    Parse candidate data from PDF resume files.
    
    Extracts:
    - Contact information (email, phone, LinkedIn)
    - Name and headline
    - Work experience
    - Education
    - Skills
    
    Uses pattern matching and heuristic section detection.
    """
    
    @property
    def parser_type(self) -> str:
        return "ResumeParser"
    
    @property
    def supported_formats(self) -> List[str]:
        return [".pdf"]
    
    def parse(self, source_path: str) -> List[CandidateFragment]:
        """
        Parse PDF resume and extract candidate data.
        
        Args:
            source_path: Path to PDF file
        
        Returns:
            List containing single CandidateFragment (one candidate per PDF)
        
        Raises:
            ParsingError: If file cannot be read or parsed
        """
        try:
            source_name = Path(source_path).name
            timestamp = datetime.now()
            provenance = {}
            
            with pdfplumber.open(source_path) as pdf:
                # Extract all text from PDF
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() or ""
            
            if not text.strip():
                raise ParsingError(f"No text found in PDF: {source_path}")
            
            # Extract various fields
            first_name, last_name, full_name = self._extract_name(text, source_name, timestamp, provenance)
            email = self._extract_email(text, source_name, timestamp, provenance)
            phone = self._extract_phone(text, source_name, timestamp, provenance)
            linkedin = self._extract_linkedin(text, source_name, timestamp, provenance)
            github = self._extract_github(text, source_name, timestamp, provenance)
            headline = self._extract_headline(text, source_name, timestamp, provenance)
            skills = self._extract_skills(text, source_name, timestamp, provenance)
            experience = self._extract_experience(text, source_name, timestamp, provenance)
            education = self._extract_education(text, source_name, timestamp, provenance)
            
            # Create contact
            contact = None
            if email or phone or linkedin or github:
                contact = ContactInformation(
                    email=email,
                    phone=phone,
                    linkedin_url=linkedin,
                    github_url=github
                )
            
            # Overall extraction confidence (lower than CSV since we're pattern matching)
            extraction_confidence = 0.70
            
            fragment = CandidateFragment(
                source=source_name,
                parser_type=self.parser_type,
                extraction_timestamp=timestamp,
                extraction_confidence=extraction_confidence,
                
                first_name=first_name,
                last_name=last_name,
                full_name=full_name,
                contact=contact,
                headline=headline,
                skills=skills,
                experience=experience,
                education=education,
                
                _provenance=provenance
            )
            
            return [fragment]
        
        except FileNotFoundError:
            raise ParsingError(f"PDF file not found: {source_path}")
        except Exception as e:
            raise ParsingError(f"Failed to parse PDF resume {source_path}: {str(e)}")
    
    def _extract_name(self, text: str, source_name: str, timestamp: datetime, 
                     provenance: dict) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """Extract name from resume (first line, usually all caps)."""
        lines = text.split('\n')
        
        # First non-empty line often contains name
        for line in lines:
            line = line.strip()
            if len(line) > 3 and len(line) < 100:
                # Check if looks like a name (words separated by space)
                words = line.split()
                if 2 <= len(words) <= 4:
                    # Likely a name
                    first_name = words[0].capitalize()
                    last_name = words[1].capitalize() if len(words) > 1 else None
                    full_name = ' '.join(words[:2]).title() if len(words) >= 2 else None
                    
                    prov = ProvenanceRecord(
                        source=source_name,
                        parser=self.parser_type,
                        field="full_name",
                        extraction_method=ExtractionMethod.REGEX_PATTERN,
                        extraction_confidence=0.8,  # Moderate confidence
                        raw_value=line,
                        timestamp=timestamp
                    )
                    provenance["full_name"] = prov
                    
                    return first_name, last_name, full_name
        
        return None, None, None
    
    def _extract_email(self, text: str, source_name: str, timestamp: datetime,
                      provenance: dict) -> Optional[str]:
        """Extract email using regex pattern."""
        pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(pattern, text)
        
        if match:
            email = match.group(0)
            prov = ProvenanceRecord(
                source=source_name,
                parser=self.parser_type,
                field="email",
                extraction_method=ExtractionMethod.REGEX_PATTERN,
                extraction_confidence=1.0,
                raw_value=email,
                timestamp=timestamp
            )
            provenance["email"] = prov
            return email
        
        return None
    
    def _extract_phone(self, text: str, source_name: str, timestamp: datetime,
                      provenance: dict) -> Optional[str]:
        """Extract phone number using regex pattern."""
        # Match various phone formats
        patterns = [
            r'\+?1?\s*\(?(\d{3})\)?\s*[-.\s]?(\d{3})\s*[-.\s]?(\d{4})',  # (XXX) XXX-XXXX
            r'\+\d{1,3}\s?\d{1,14}',  # International format
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                phone = match.group(0)
                prov = ProvenanceRecord(
                    source=source_name,
                    parser=self.parser_type,
                    field="phone",
                    extraction_method=ExtractionMethod.REGEX_PATTERN,
                    extraction_confidence=0.9,
                    raw_value=phone,
                    timestamp=timestamp
                )
                provenance["phone"] = prov
                return phone
        
        return None
    
    def _extract_linkedin(self, text: str, source_name: str, timestamp: datetime,
                         provenance: dict) -> Optional[str]:
        """Extract LinkedIn URL."""
        pattern = r'linkedin\.com/in/[\w\-]+'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            url = f"https://www.{match.group(0)}"
            prov = ProvenanceRecord(
                source=source_name,
                parser=self.parser_type,
                field="linkedin_url",
                extraction_method=ExtractionMethod.REGEX_PATTERN,
                extraction_confidence=1.0,
                raw_value=url,
                timestamp=timestamp
            )
            provenance["linkedin_url"] = prov
            return url
        
        return None
    
    def _extract_github(self, text: str, source_name: str, timestamp: datetime,
                       provenance: dict) -> Optional[str]:
        """Extract GitHub URL."""
        pattern = r'github\.com/[\w\-]+'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            url = f"https://www.{match.group(0)}"
            prov = ProvenanceRecord(
                source=source_name,
                parser=self.parser_type,
                field="github_url",
                extraction_method=ExtractionMethod.REGEX_PATTERN,
                extraction_confidence=1.0,
                raw_value=url,
                timestamp=timestamp
            )
            provenance["github_url"] = prov
            return url
        
        return None
    
    def _extract_headline(self, text: str, source_name: str, timestamp: datetime,
                         provenance: dict) -> Optional[str]:
        """Extract job title/headline (usually second line after name)."""
        lines = text.split('\n')
        
        # Skip first line (name), check second line
        if len(lines) > 1:
            for i in range(1, min(3, len(lines))):
                line = lines[i].strip()
                if line and len(line) < 100 and len(line) > 5:
                    # Check if looks like a title
                    if any(keyword in line.lower() for keyword in 
                           ['engineer', 'manager', 'developer', 'analyst', 'designer', 'specialist']):
                        prov = ProvenanceRecord(
                            source=source_name,
                            parser=self.parser_type,
                            field="headline",
                            extraction_method=ExtractionMethod.REGEX_PATTERN,
                            extraction_confidence=0.7,
                            raw_value=line,
                            timestamp=timestamp
                        )
                        provenance["headline"] = prov
                        return line
        
        return None
    
    def _extract_skills(self, text: str, source_name: str, timestamp: datetime,
                       provenance: dict) -> List[Skill]:
        """Extract skills from 'Skills' section."""
        skills = []
        
        # Find Skills section
        skill_section = self._find_section(text, ['skills', 'competencies', 'technical skills'])
        
        if skill_section:
            # Parse skills (usually comma or semicolon separated on one or multiple lines)
            for skill_text in re.split(r'[,;]|\n', skill_section):
                skill_name = skill_text.strip()
                if skill_name and len(skill_name) < 50:
                    skill = Skill(
                        name=skill_name,
                        _provenance={
                            "name": ProvenanceRecord(
                                source=source_name,
                                parser=self.parser_type,
                                field="skills[].name",
                                extraction_method=ExtractionMethod.REGEX_PATTERN,
                                extraction_confidence=0.8,
                                raw_value=skill_name,
                                timestamp=timestamp
                            )
                        }
                    )
                    skills.append(skill)
        
        return skills
    
    def _extract_experience(self, text: str, source_name: str, timestamp: datetime,
                           provenance: dict) -> List[Experience]:
        """Extract work experience from resume."""
        experience = []
        
        # Find Experience section
        exp_section = self._find_section(text, 
                                        ['experience', 'work experience', 'professional experience', 'employment'])
        
        if exp_section:
            # Heuristic: experiences often start with company name or title in bold/caps
            # This is simplified; real parsing would be more sophisticated
            lines = exp_section.split('\n')
            
            current_company = None
            current_title = None
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # If line looks like company (all caps or contains "Inc", "Corp", etc.)
                if any(corp_word in line for corp_word in ['Inc', 'Corp', 'LLC', 'Ltd', 'Co.']):
                    if current_company and current_title:
                        exp = Experience(
                            company=current_company,
                            title=current_title,
                            _provenance={
                                "company": ProvenanceRecord(
                                    source=source_name,
                                    parser=self.parser_type,
                                    field="experience[].company",
                                    extraction_method=ExtractionMethod.REGEX_PATTERN,
                                    extraction_confidence=0.7,
                                    raw_value=current_company,
                                    timestamp=timestamp
                                )
                            }
                        )
                        experience.append(exp)
                    current_company = line
                    current_title = None
                
                # If previous company exists and this looks like a title
                elif current_company and not current_title:
                    if any(keyword in line.lower() for keyword in 
                           ['engineer', 'manager', 'developer', 'analyst', 'lead']):
                        current_title = line
            
            # Add last experience
            if current_company and current_title:
                exp = Experience(
                    company=current_company,
                    title=current_title,
                    _provenance={
                        "company": ProvenanceRecord(
                            source=source_name,
                            parser=self.parser_type,
                            field="experience[].company",
                            extraction_method=ExtractionMethod.REGEX_PATTERN,
                            extraction_confidence=0.7,
                            raw_value=current_company,
                            timestamp=timestamp
                        )
                    }
                )
                experience.append(exp)
        
        return experience
    
    def _extract_education(self, text: str, source_name: str, timestamp: datetime,
                          provenance: dict) -> List[Education]:
        """Extract education from resume."""
        education = []
        
        # Find Education section
        edu_section = self._find_section(text, ['education', 'academic', 'qualifications'])
        
        if edu_section:
            # Look for degree keywords
            degree_keywords = ['bachelor', 'master', 'phd', 'diploma', 'associate', 'b.s', 'b.a', 'm.s', 'm.a']
            
            for line in edu_section.split('\n'):
                line = line.strip()
                if any(keyword in line.lower() for keyword in degree_keywords):
                    # Try to parse line
                    # Format usually: "Bachelor of Science in Computer Science" or similar
                    degree = line
                    institution = None  # Would need more parsing to extract
                    
                    edu = Education(
                        institution=institution or "Unknown",
                        degree=degree,
                        _provenance={
                            "degree": ProvenanceRecord(
                                source=source_name,
                                parser=self.parser_type,
                                field="education[].degree",
                                extraction_method=ExtractionMethod.REGEX_PATTERN,
                                extraction_confidence=0.6,
                                raw_value=degree,
                                timestamp=timestamp
                            )
                        }
                    )
                    education.append(edu)
        
        return education
    
    def _find_section(self, text: str, section_keywords: List[str]) -> Optional[str]:
        """
        Find a section of resume based on keywords.
        
        Returns text from section header until next section or end.
        """
        lines = text.split('\n')
        
        section_start = None
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            
            # Check if line contains any section keyword
            if any(keyword in line_lower for keyword in section_keywords):
                section_start = i
                break
        
        if section_start is None:
            return None
        
        # Extract text until next section header
        section_text = []
        for i in range(section_start + 1, len(lines)):
            line = lines[i].strip()
            
            # Check if we hit another section (all caps line or common section names)
            if (line and len(line) < 50 and 
                (line.isupper() or any(word in line.lower() for word in 
                                      ['experience', 'education', 'skills', 'summary', 
                                       'about', 'contact', 'projects', 'certifications']))):
                break
            
            if line:
                section_text.append(line)
        
        return '\n'.join(section_text) if section_text else None
