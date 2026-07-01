"""
Plain Text Parser: Extract candidate data from unstructured .txt resume files.

Handles free-form resume text with no guaranteed structure.
Uses the same heuristic section-detection and regex extraction as ResumeParser,
but reads raw text instead of using pdfplumber — making it a true unstructured
(non-PDF) source type.

Source type: UNSTRUCTURED (plain text)
Extraction confidence: 0.65  (lower than PDF since no page metadata, lower than CSV)
"""

from typing import List, Optional, Tuple
from datetime import datetime
from pathlib import Path
import re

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


class PlainTextParser(BaseParser):
    """
    Parse candidate data from unstructured plain-text resume files (.txt).

    Extracts via pattern matching and heuristic section detection:
    - Name (first non-empty short line, 2–4 words)
    - Email, phone, LinkedIn, GitHub (regex)
    - Headline / title (line beneath name or matching job-title patterns)
    - Skills (section headed by SKILLS / TECHNOLOGIES / TOOLS)
    - Work experience (section headed by EXPERIENCE / WORK HISTORY)
    - Education (section headed by EDUCATION / ACADEMIC)

    Confidence: 0.65 — unstructured text is harder to parse reliably.
    """

    @property
    def parser_type(self) -> str:
        return "PlainTextParser"

    @property
    def supported_formats(self) -> List[str]:
        return [".txt"]

    # ------------------------------------------------------------------ #
    # Public interface
    # ------------------------------------------------------------------ #

    def parse(self, source_path: str) -> List[CandidateFragment]:
        """
        Parse a plain-text resume and return a list with one CandidateFragment.

        Args:
            source_path: Absolute or relative path to the .txt file.

        Returns:
            List containing a single CandidateFragment.

        Raises:
            ParsingError: If the file cannot be read or contains no usable text.
        """
        try:
            source_name = Path(source_path).name
            timestamp = datetime.now()
            provenance: dict = {}

            with open(source_path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()

            if not text.strip():
                raise ParsingError(f"Plain-text file is empty: {source_path}")

            # ── extraction ────────────────────────────────────────────── #
            first_name, last_name, full_name = self._extract_name(
                text, source_name, timestamp, provenance
            )
            email    = self._extract_email(text, source_name, timestamp, provenance)
            phone    = self._extract_phone(text, source_name, timestamp, provenance)
            linkedin = self._extract_linkedin(text, source_name, timestamp, provenance)
            github   = self._extract_github(text, source_name, timestamp, provenance)
            headline = self._extract_headline(text, source_name, timestamp, provenance)
            summary  = self._extract_summary(text, source_name, timestamp, provenance)
            location = self._extract_location(text, source_name, timestamp, provenance)
            skills   = self._extract_skills(text, source_name, timestamp, provenance)
            experience = self._extract_experience(text, source_name, timestamp, provenance)
            education  = self._extract_education(text, source_name, timestamp, provenance)

            # ── contact block ─────────────────────────────────────────── #
            contact = None
            if email or phone or linkedin or github:
                contact = ContactInformation(
                    email=email,
                    phone=phone,
                    linkedin_url=linkedin,
                    github_url=github,
                )

            fragment = CandidateFragment(
                source=source_name,
                parser_type=self.parser_type,
                extraction_timestamp=timestamp,
                extraction_confidence=0.65,   # unstructured → lower confidence

                first_name=first_name,
                last_name=last_name,
                full_name=full_name,
                contact=contact,
                headline=headline,
                summary=summary,
                location=location,
                skills=skills,
                experience=experience,
                education=education,

                _provenance=provenance,
            )

            return [fragment]

        except FileNotFoundError:
            raise ParsingError(f"Plain-text file not found: {source_path}")
        except ParsingError:
            raise
        except Exception as exc:
            raise ParsingError(
                f"Unexpected error parsing plain-text file {source_path}: {exc}"
            )

    # ------------------------------------------------------------------ #
    # Private helpers — each mirrors the ResumeParser approach
    # ------------------------------------------------------------------ #

    def _make_prov(
        self,
        source_name: str,
        field: str,
        raw_value: str,
        timestamp: datetime,
        method: ExtractionMethod = ExtractionMethod.REGEX_PATTERN,
        confidence: float = 0.80,
    ) -> ProvenanceRecord:
        return ProvenanceRecord(
            source=source_name,
            parser=self.parser_type,
            field=field,
            extraction_method=method,
            extraction_confidence=confidence,
            raw_value=raw_value,
            timestamp=timestamp,
        )

    def _extract_name(
        self,
        text: str,
        source_name: str,
        timestamp: datetime,
        provenance: dict,
    ) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Heuristic: the name is usually the first non-empty line that has
        2–4 words, no digits, and no special punctuation like '@' or ':'.
        """
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            words = line.split()
            if (
                2 <= len(words) <= 4
                and not re.search(r"[@:/\\|]", line)
                and not any(c.isdigit() for c in line)
                and len(line) < 60
            ):
                first_name = words[0].capitalize()
                last_name  = words[-1].capitalize() if len(words) > 1 else None
                full_name  = " ".join(w.capitalize() for w in words[:2])
                provenance["full_name"] = self._make_prov(
                    source_name, "full_name", line, timestamp,
                    ExtractionMethod.REGEX_PATTERN, 0.78,
                )
                return first_name, last_name, full_name

        return None, None, None

    def _extract_email(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
        match = re.search(pattern, text)
        if match:
            provenance["email"] = self._make_prov(
                source_name, "email", match.group(0), timestamp,
                ExtractionMethod.REGEX_PATTERN, 1.0,
            )
            return match.group(0)
        return None

    def _extract_phone(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        pattern = (
            r"(?:\+?1[-.\s]?)?"
            r"(?:\(?\d{3}\)?[-.\s]?)"
            r"\d{3}[-.\s]?\d{4}"
        )
        match = re.search(pattern, text)
        if match:
            provenance["phone"] = self._make_prov(
                source_name, "phone", match.group(0), timestamp,
                ExtractionMethod.REGEX_PATTERN, 0.90,
            )
            return match.group(0)
        return None

    def _extract_linkedin(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        pattern = r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            provenance["linkedin_url"] = self._make_prov(
                source_name, "linkedin_url", match.group(0), timestamp,
                ExtractionMethod.REGEX_PATTERN, 0.95,
            )
            return match.group(0)
        return None

    def _extract_github(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        pattern = r"https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            provenance["github_url"] = self._make_prov(
                source_name, "github_url", match.group(0), timestamp,
                ExtractionMethod.REGEX_PATTERN, 0.95,
            )
            return match.group(0)
        return None

    def _extract_headline(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        """
        Headline: typically the second or third non-empty line, OR
        a line matching common job-title keywords.
        """
        JOB_KEYWORDS = re.compile(
            r"\b(engineer|developer|manager|designer|analyst|architect|"
            r"scientist|lead|senior|principal|director|consultant|"
            r"specialist|intern)\b",
            re.IGNORECASE,
        )
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        # Skip first line (name), look at lines 1-4 for a title-like line
        for line in lines[1:5]:
            if (
                JOB_KEYWORDS.search(line)
                and len(line) < 120
                and not re.search(r"[@]", line)
            ):
                provenance["headline"] = self._make_prov(
                    source_name, "headline", line, timestamp,
                    ExtractionMethod.REGEX_PATTERN, 0.75,
                )
                return line
        return None

    def _extract_location(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        """
        Location: line containing a US city+state pattern or 'Remote'.
        """
        LOC_PATTERN = re.compile(
            r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)?,?\s*[A-Z]{2})\b|Remote",
            re.IGNORECASE,
        )
        for line in text.splitlines()[:15]:   # only look near top of resume
            m = LOC_PATTERN.search(line)
            if m:
                loc = m.group(0).strip()
                provenance["location"] = self._make_prov(
                    source_name, "location", loc, timestamp,
                    ExtractionMethod.REGEX_PATTERN, 0.72,
                )
                return loc
        return None

    def _extract_summary(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> Optional[str]:
        """
        Summary: paragraph under a SUMMARY / PROFILE / OBJECTIVE heading.
        """
        SUMMARY_RE = re.compile(
            r"(?:SUMMARY|PROFILE|OBJECTIVE|ABOUT)\s*\n+(.*?)(?:\n\s*\n|\n[A-Z]{3,})",
            re.IGNORECASE | re.DOTALL,
        )
        m = SUMMARY_RE.search(text)
        if m:
            summary = " ".join(m.group(1).split())[:500]
            provenance["summary"] = self._make_prov(
                source_name, "summary", summary, timestamp,
                ExtractionMethod.PARSED, 0.70,
            )
            return summary
        return None

    def _extract_skills(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> List[Skill]:
        """
        Skills: comma- or semicolon-separated items in a SKILLS section,
        or bullet-point lines beneath it.
        """
        SKILLS_RE = re.compile(
            r"(?:SKILLS?|TECHNOLOGIES?|TOOLS?|TECH STACK|EXPERTISE)\s*[:\n]+"
            r"(.*?)(?:\n\s*\n|\n[A-Z]{3,}|$)",
            re.IGNORECASE | re.DOTALL,
        )
        m = SKILLS_RE.search(text)
        if not m:
            return []

        block = m.group(1)
        # Split on commas, semicolons, bullets, newlines, pipes
        raw_skills = re.split(r"[,;|\n•\-–]+", block)
        skills = []
        for raw in raw_skills:
            name = raw.strip().strip("•-–").strip()
            if 1 < len(name) < 50:
                skills.append(
                    Skill(
                        name=name,
                        proficiency="intermediate",
                        endorsements_count=0,
                    )
                )
        return skills[:20]   # cap at 20

    def _extract_experience(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> List[Experience]:
        """
        Experience: blocks under EXPERIENCE / WORK HISTORY heading.
        Each block is company + title + optional dates.
        Dates are stripped (not passed to Pydantic) since partial strings
        like 'June 2021' cannot be coerced to date objects.
        """
        EXP_RE = re.compile(
            r"(?:EXPERIENCE|WORK HISTORY|EMPLOYMENT|POSITIONS?)\s*[:\n]+"
            r"(.*?)(?:\n\s*\n\s*[A-Z]{3,}|$)",
            re.IGNORECASE | re.DOTALL,
        )
        m = EXP_RE.search(text)
        if not m:
            return []

        block = m.group(1)
        DATE_RE = re.compile(
            r"(\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
            r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
            r"Nov(?:ember)?|Dec(?:ember)?)[\w]*"
            r"\.?\s+\d{4}|\d{4})\s*[-–]\s*"
            r"(\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
            r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
            r"Nov(?:ember)?|Dec(?:ember)?)[\w]*"
            r"\.?\s+\d{4}|\d{4}|Present|Current)",
            re.IGNORECASE,
        )

        experiences = []
        lines = [l.strip() for l in block.splitlines() if l.strip()]

        i = 0
        while i < len(lines) and len(experiences) < 8:
            line = lines[i]
            date_match = DATE_RE.search(line)
            is_current = False
            if date_match:
                end_raw = date_match.group(2)
                is_current = end_raw.lower() in ("present", "current")

            # Title is often "Role @ Company" or two consecutive lines
            if "@" in line or " at " in line.lower():
                parts = re.split(r"@| at ", line, maxsplit=1, flags=re.IGNORECASE)
                title   = parts[0].strip()
                company = parts[1].strip() if len(parts) > 1 else "Unknown"
            elif i + 1 < len(lines):
                title   = line
                company = lines[i + 1]
                i += 1
            else:
                title   = line
                company = "Unknown"

            # Strip date fragment from title/company
            title   = DATE_RE.sub("", title).strip(" -–|")
            company = DATE_RE.sub("", company).strip(" -–|")

            if title or company:
                experiences.append(
                    Experience(
                        company=company or "Unknown",
                        title=title or "Unknown",
                        # start_date / end_date intentionally omitted —
                        # partial text dates ("June 2021") can't coerce to date
                        is_current=is_current,
                    )
                )
            i += 1

        return experiences

    def _extract_education(
        self, text: str, source_name: str, timestamp: datetime, provenance: dict
    ) -> List[Education]:
        """
        Education: blocks under EDUCATION / ACADEMIC heading.
        Uses field_of_study (correct model field name).
        """
        EDU_RE = re.compile(
            r"(?:EDUCATION|ACADEMIC|QUALIFICATIONS?)\s*[:\n]+"
            r"(.*?)(?:\n\s*\n\s*[A-Z]{3,}|$)",
            re.IGNORECASE | re.DOTALL,
        )
        m = EDU_RE.search(text)
        if not m:
            return []

        block = m.group(1)
        DEGREE_KEYWORDS = re.compile(
            r"\b(B\.?S\.?|B\.?A\.?|M\.?S\.?|M\.?A\.?|Ph\.?D\.?|MBA|"
            r"Bachelor|Master|Doctor|Associate|Diploma)\b",
            re.IGNORECASE,
        )

        educations = []
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        i = 0
        while i < len(lines) and len(educations) < 4:
            line = lines[i]
            deg_match = DEGREE_KEYWORDS.search(line)
            if deg_match:
                degree = deg_match.group(0)
                # Field of study: text after degree keyword
                after = line[deg_match.end():].strip(" ,-in")
                field_of_study = after.split("\n")[0].strip()[:80] if after else None

                # Institution: next non-empty line that isn't a year or degree
                institution = None
                if i + 1 < len(lines) and not DEGREE_KEYWORDS.search(lines[i + 1]):
                    institution = lines[i + 1]
                    i += 1

                educations.append(
                    Education(
                        institution=institution or "Unknown",
                        degree=degree,
                        field_of_study=field_of_study or None,
                    )
                )
            i += 1

        return educations
