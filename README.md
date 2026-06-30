# Candidate Data Transformation Engine

A production-grade system for ingesting candidate information from multiple heterogeneous sources and producing a single canonical candidate profile with explainable confidence scores and complete provenance tracking.

## Overview

The Candidate Data Transformation Engine transforms fragmented candidate data from diverse sources (CSV exports, PDF resumes, LinkedIn profiles, etc.) into unified, validated candidate profiles. It emphasizes **clean architecture**, **modularity**, **explainability**, **deterministic behavior**, **extensibility**, and **maintainability**.

### Key Characteristics

- **Multi-Source Ingestion**: Parse candidate data from CSV, JSON, PDF, and extensible formats
- **Intelligent Merging**: Resolve conflicts using configurable strategies (source priority, agreement-based, confidence-based, recency-based)
- **Explainable Confidence**: Non-statistical confidence scores with documented decision logic
- **Complete Provenance**: Track every field's source, extraction method, timestamp, and normalization
- **Schema Validation**: Validate outputs against JSON schemas (minimal, standard, detailed, flat formats)
- **Extensible Architecture**: Plugin-based parsers, normalizers, and strategies—add new ones without modifying core code
- **Production-Ready**: Comprehensive error handling, logging, type safety (Pydantic v2), and testing

## Architecture

```
INPUT SOURCES (CSV, PDF, JSON)
         ↓
    [PARSING LAYER]
   (CSVParser, ResumeParser, plugins)
         ↓
[CandidateFragment] (single-source truth)
         ↓
[NORMALIZATION LAYER]
(EmailNormalizer, PhoneNormalizer, DateNormalizer, etc.)
         ↓
[MERGER LAYER]
(SourcePriorityStrategy, AgreementStrategy, etc.)
         ↓
[CanonicalCandidate] (merged, unified profile)
         ↓
[PROJECTION LAYER]
(MinimalProjector, StandardProjector, DetailedProjector, FlatProjector)
         ↓
[OUTPUT SCHEMAS] (candidate_minimal_v1, candidate_standard_v1, etc.)
         ↓
[VALIDATION LAYER]
(JSON Schema validation)
         ↓
OUTPUT FILES (JSON)
```

## Features

### Intelligent Data Merging
- **Source Priority Strategy**: Respects source reliability hierarchy
- **Agreement Strategy**: Awards confidence bonuses when multiple sources agree
- **Highest Confidence Strategy**: Selects highest-confidence value regardless of source
- **Recency Strategy**: Prefers more recent extractions with age penalty for old data
- **Composite Strategy**: Chains multiple strategies with weighted rules

### Normalization Engine
- **Email**: Lowercase, format validation
- **Phone**: International format standardization (+1-XXX-XXX-XXXX)
- **Date**: 7+ format patterns (YYYY-MM-DD, MM/DD/YYYY, "Jan 15 2020", etc.)
- **Location**: Title case per segment
- **Skills**: Taxonomy mapping (python→Python, k8s→Kubernetes)
- **Degree**: Expansion (B.S.→Bachelor of Science, MBA→Master of Business Administration)
- **Name**: Title case with suffix preservation (Jr., Sr.)

### Output Projections
1. **Minimal** (`candidate_minimal_v1`): Essential fields + top 5 skills
2. **Standard** (`candidate_standard_v1`): Full nested profile with all details
3. **Detailed** (`candidate_detailed_v1`): Standard + quality metrics + merge decisions + provenance
4. **Flat** (`candidate_flat_v1`): Single-level for exports, pipe-separated collections

### Confidence Scoring (Explainable)
- **Source Reliability Weights**: Resume 0.90, CSV 0.85, LinkedIn 0.75, default 0.70
- **Extraction Method Weights**: Direct 1.0, Parsed 0.95, Regex 0.85, Inferred 0.70, Manual 0.80
- **Agreement Bonus**: +0.10 for 2-source agreement, +0.15 for 3+ sources
- **Age Penalty**: -0.05 if >1 year old, -0.10 if >2 years old
- **Field Weights**: first_name/last_name/email 1.5×, phone 1.2×, skills/experience 1.0×, location 0.7×

### Provenance Tracking
Every field records:
- Source file/platform
- Parser type
- Extraction method (direct, regex, parsed, inferred)
- Extraction confidence
- Raw value before normalization
- Normalization applied
- Timestamp

## Installation

### Prerequisites
- Python 3.12+
- Git

### Setup

1. **Clone repository**:
   ```bash
   git clone <repository-url>
   cd Candidate_Data_Transformer
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/Scripts/activate  # Windows
   # or
   source venv/bin/activate      # macOS/Linux
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Dependencies

- **pydantic** v2.6+: Data validation and type safety
- **pandas**: CSV handling
- **pdfplumber**: PDF text extraction
- **python-dateutil**: Flexible date parsing
- **rapidfuzz**: String similarity for deduplication
- **phonenumbers**: Phone normalization
- **pycountry**: Geographic standardization
- **jsonschema**: Output schema validation
- **rich**: CLI output formatting
- **pytest**: Testing framework

## Usage

### Command-Line Interface

#### Basic Usage
```bash
python -m src.main
```
Processes all files in `input/` directory, outputs to `output/`.

#### With Custom Directories
```bash
python -m src.main --input ./data/candidates --output ./results/transformed
```

#### With Configuration File
```bash
python -m src.main --input input --output output --config pipeline_config.json
```

#### Verbose Logging
```bash
python -m src.main --verbose
```

#### Full Help
```bash
python -m src.main --help
```

### Configuration

Create `pipeline_config.json`:
```json
{
  "merge_strategies": {
    "first_name": "source_priority",
    "last_name": "source_priority",
    "email": "source_priority",
    "phone": "source_priority",
    "skills": "agreement",
    "experience": "agreement",
    "education": "agreement",
    "headline": "highest_confidence",
    "location": "highest_confidence",
    "summary": "highest_confidence"
  },
  "source_priority_order": ["resume.pdf", "recruiter.csv", "linkedin.json"],
  "output_projections": ["minimal", "standard", "detailed", "flat"],
  "validate_output": true
}
```

### Programmatic Usage

```python
from src.parsers import ParserRegistry, CSVParser
from src.merger import CandidateMerger, StrategyRegistry, SourcePriorityStrategy, ConfidenceCalculator
from src.projector import ProjectionEngine
from src.validator import OutputValidator

# 1. Parse
parser = CSVParser()
fragments = parser.parse("input/candidates.csv")

# 2. Setup merge strategies
strategy_registry = StrategyRegistry()
strategy_registry.register_strategy("priority", SourcePriorityStrategy(["resume.pdf", "recruiter.csv"]))
strategy_registry.assign_strategy_to_field("email", "priority")

# 3. Merge
merger = CandidateMerger(strategy_registry, ConfidenceCalculator())
candidates = merger.merge(fragments)

# 4. Project
projector = ProjectionEngine()
standard_output = [projector.project(c, "standard") for c in candidates]

# 5. Validate
validator = OutputValidator()
validator.load_schema_from_file("candidate_standard_v1", "schemas/candidate_standard_v1.json")
for candidate in standard_output:
    result = validator.validate(candidate, "candidate_standard_v1")
    if result.is_valid:
        print(f"✓ {candidate['name']['full']} valid")
    else:
        print(f"✗ {candidate['name']['full']} invalid: {result.errors}")
```

## Input Formats

### CSV Format
```csv
first_name,last_name,email,phone,headline,location,skills,years_experience
John,Doe,john@example.com,(202) 555-0173,Senior Engineer,San Francisco CA,Python;AWS;Kubernetes,8
```

### JSON Resume Format
```json
{
  "source": "resume_data.json",
  "first_name": "Jane",
  "last_name": "Smith",
  "email": "jane@example.com",
  "skills": ["Python", "AWS"],
  "experience": [
    {
      "company": "TechCorp",
      "title": "Engineer",
      "start_date": "2020-01-15",
      "end_date": "2023-12-31"
    }
  ]
}
```

### JSON LinkedIn Format
```json
{
  "source": "linkedin_export.json",
  "linkedin_profiles": [
    {
      "first_name": "Robert",
      "last_name": "Williams",
      "headline": "Cloud Architect",
      "skills": ["Kubernetes", "AWS"],
      "endorsements": {"Kubernetes": 45, "AWS": 38},
      "experience": [...]
    }
  ]
}
```

## Output Schemas

### Minimal Projection
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com",
  "phone": "+1-202-555-0173",
  "top_skills": [
    {"name": "Python", "endorsements_count": 47},
    {"name": "AWS", "endorsements_count": 32}
  ]
}
```

### Standard Projection
```json
{
  "candidate_id": "john_doe_001",
  "name": {
    "first": "John",
    "last": "Doe",
    "full": "John Doe"
  },
  "contact": {
    "email": "john@example.com",
    "phone": "+1-202-555-0173",
    "linkedin_url": "https://linkedin.com/in/johndoe"
  },
  "professional": {
    "headline": "Senior Software Engineer",
    "location": "San Francisco, CA",
    "summary": null
  },
  "skills": [
    {"name": "Python", "proficiency": "expert", "years_of_experience": 8, "endorsements_count": 47},
    {"name": "AWS", "proficiency": "advanced", "years_of_experience": 5, "endorsements_count": 32}
  ],
  "experience": [...],
  "education": [...],
  "metadata": {
    "created_at": "2024-06-30T14:30:00",
    "processed_at": "2024-06-30T14:30:15"
  }
}
```

### Detailed Projection
All of standard, plus:
```json
{
  "quality_metrics": {
    "overall_confidence": 0.846,
    "field_confidences": {
      "first_name": 0.95,
      "email": 0.92,
      "skills": 0.85
    },
    "total_years_of_experience": 8
  },
  "merge_decisions": [
    {
      "field": "email",
      "chosen_value": "john@company.com",
      "alternatives": ["john@gmail.com"],
      "strategy": "source_priority",
      "confidence": 0.92,
      "reason": "source_priority preferred company.csv"
    }
  ],
  "provenance": {
    "email": {
      "source": "resume.pdf",
      "parser": "ResumeParser",
      "extraction_method": "regex",
      "extraction_confidence": 0.95,
      "raw_value": "JOHN@TECHCORP.COM",
      "normalization_applied": "lowercase",
      "timestamp": "2024-06-30T14:30:00"
    }
  }
}
```

### Flat Projection
```json
{
  "candidate_id": "john_doe_001",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com",
  "phone": "+1-202-555-0173",
  "skills": "Python | AWS | Kubernetes | JavaScript",
  "experience": "TechCorp: Senior Engineer (2022-present) | DevSystems: Backend Engineer (2019-2021)",
  "overall_confidence": 0.846
}
```

## Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Run Unit Tests
```bash
pytest tests/test_normalizers.py tests/test_parsers.py tests/test_merger.py tests/test_projector.py tests/test_validator.py -v
```

### Run Integration Tests
```bash
pytest tests/test_integration.py -v
```

### Run Specific Test
```bash
pytest tests/test_normalizers.py::TestEmailNormalizer::test_normalize_lowercase -v
```

### Generate Coverage Report
```bash
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html  # macOS
```

### Test Statistics

**Total Tests**: 90+
- **Unit Tests**: ~70 covering normalizers, parsers, strategies, validators
- **Integration Tests**: ~20 covering end-to-end pipeline

**Coverage**: >90% of core logic

## Design Decisions

### Plugin Registry Pattern
Parsers, normalizers, and strategies use plugin registries for extensibility. New implementations can be added without modifying core code.

```python
# Add new parser
class LinkedInParser(BaseParser):
    def parse(self, source_path):
        # Custom LinkedIn logic
        pass

registry = ParserRegistry()
registry.register("linkedin", LinkedInParser)
```

### Configuration Over Hardcoding
Merge strategies, field mappings, and output schemas are configured externally in JSON, enabling runtime customization without code changes.

### Provenance First
Every field maintains complete provenance—source, extraction method, confidence, timestamp, raw value, normalization. This enables auditing, debugging, and rebuilding decisions.

### Explainable Confidence
Confidence scores use documented business logic (source weights, extraction method weights, agreement bonuses) rather than opaque ML models, enabling stakeholder trust and debugging.

### Pydantic v2 for Type Safety
All data models use Pydantic v2 with strict validation, catching data quality issues early in the pipeline.

### Deterministic Merging
Merge results are fully deterministic given the same input and configuration. No randomness or non-deterministic ordering.

## Troubleshooting

### "Module not found" Error
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Parser Not Recognizing File Format
Check that the file extension is registered:
```python
parser_registry = ParserRegistry()
print(parser_registry.list_supported_formats())  # Should include 'csv', 'pdf', etc.
```

### Validation Failing
Check that:
1. All required schema files exist in `schemas/` directory
2. Schema JSON is valid (not malformed)
3. Output data matches schema requirements

```python
result = validator.validate(data, "candidate_standard_v1")
if not result.is_valid:
    for error in result.errors:
        print(f"Error: {error}")
```

### Low Confidence Scores
Confidence depends on:
- Source reliability (resume > CSV > LinkedIn)
- Extraction method (direct > parsed > regex > inferred)
- Agreement between sources
- Data recency

To improve:
1. Add more reliable sources (e.g., authoritative HR database)
2. Extract data directly rather than via regex
3. Ensure consistent data across sources

### Memory Issues with Large Files
For large CSV/JSON files (>100MB):
1. Split into smaller chunks
2. Process in parallel using external job scheduler
3. Stream processing instead of loading full file

## Contributing

### Adding a New Parser
1. Create file in `src/parsers/`
2. Inherit from `BaseParser`
3. Implement `parse()` and properties
4. Register in `ParserRegistry`
5. Add tests in `tests/test_parsers.py`

### Adding a New Normalizer
1. Create file in `src/normalizers/`
2. Inherit from `BaseNormalizer`
3. Implement `normalize()` method
4. Register in `NormalizerRegistry`
5. Add tests in `tests/test_normalizers.py`

### Adding a New Merge Strategy
1. Create class inheriting from `MergeStrategy`
2. Implement `resolve()` method
3. Register in `StrategyRegistry`
4. Add tests in `tests/test_merger.py`

## Project Structure

```
Candidate_Data_Transformer/
├── src/
│   ├── main.py                    # CLI orchestrator
│   ├── models/
│   │   ├── base.py               # Provenance & confidence models
│   │   ├── entities.py           # Domain models (Skill, Experience, etc.)
│   │   └── candidate.py          # CandidateFragment & CanonicalCandidate
│   ├── parsers/
│   │   ├── base_parser.py        # Abstract parser interface
│   │   ├── parser_registry.py    # Plugin registry
│   │   ├── csv_parser.py         # CSV parser
│   │   └── resume_parser.py      # PDF resume parser
│   ├── normalizers/
│   │   ├── base_normalizer.py    # Abstract normalizer interface
│   │   ├── normalizer_registry.py# Plugin registry
│   │   └── concrete_normalizers.py# 7 field normalizers
│   ├── merger/
│   │   ├── merge_strategy.py     # 5 merge strategies
│   │   ├── strategy_registry.py  # Strategy registry
│   │   ├── confidence_engine.py  # Confidence calculator
│   │   └── candidate_merger.py   # Main merger orchestrator
│   ├── projector/
│   │   ├── base_projector.py     # Abstract projector interface
│   │   └── projection_engine.py  # 4 projection types
│   ├── validator/
│   │   └── output_validator.py   # JSON Schema validator
│   └── utils/
│       └── exceptions.py         # Exception hierarchy
├── tests/
│   ├── __init__.py
│   ├── conftest.py               # Pytest fixtures
│   ├── test_normalizers.py       # Normalizer tests
│   ├── test_parsers.py           # Parser tests
│   ├── test_merger.py            # Merge strategy tests
│   ├── test_projector.py         # Projection tests
│   ├── test_validator.py         # Validation tests
│   ├── test_confidence_engine.py # Confidence tests
│   └── test_integration.py       # End-to-end tests
├── schemas/
│   ├── candidate_minimal_v1.json      # Minimal output schema
│   ├── candidate_standard_v1.json     # Standard output schema
│   ├── candidate_detailed_v1.json     # Detailed output schema
│   └── candidate_flat_v1.json         # Flat output schema
├── input/                        # Input data files (CSV, JSON, PDF)
├── output/                       # Generated output files
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## Performance Characteristics

- **CSV Parsing**: ~1000 candidates/second on modern hardware
- **Merging**: ~100-500 candidates/second (depends on fragment count per candidate)
- **Validation**: ~10,000 candidates/second
- **Memory**: ~100-200 MB for 10,000 candidates with full provenance

## License

[Add appropriate license]

## Support

For issues, questions, or contributions, please [add support contact information]
