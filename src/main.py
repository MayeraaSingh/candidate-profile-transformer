"""
Candidate Data Transformation Engine - CLI Orchestrator

This module serves as the entry point for the transformation pipeline, coordinating
all components (parsers, normalizers, merger, projector, validator) into a cohesive
production-grade workflow.

Design:
- Plugin-based architecture for extensibility
- Configuration-driven strategy selection
- Comprehensive logging and error handling
- Support for multiple input formats and output schemas
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.models import CandidateFragment, CanonicalCandidate
from src.parsers import (
    ParserRegistry,
    CSVParser,
    ResumeParser,
    PlainTextParser,
)
from src.normalizers import NormalizerRegistry
from src.merger import (
    CandidateMerger,
    StrategyRegistry,
    SourcePriorityStrategy,
    AgreementStrategy,
    HighestConfidenceStrategy,
    RecencyStrategy,
    CompositeStrategy,
    ConfidenceCalculator,
)
from src.projector import ProjectionEngine
from src.validator import OutputValidator
from src.utils import ParsingError, MergeError, ProjectionError, ValidationError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class TransformationConfig:
    """Loads and manages transformation configuration."""

    DEFAULT_CONFIG = {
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
            "summary": "highest_confidence",
        },
        "source_priority_order": ["resume.pdf", "recruiter.csv", "linkedin.json"],
        "output_projections": ["standard"],
        "validate_output": True,
    }

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration from file or use defaults."""
        if config_path and config_path.exists():
            try:
                with open(config_path, "r") as f:
                    self.config = json.load(f)
                logger.info(f"Loaded configuration from {config_path}")
            except Exception as e:
                logger.warning(f"Failed to load config from {config_path}: {e}. Using defaults.")
                self.config = self.DEFAULT_CONFIG.copy()
        else:
            self.config = self.DEFAULT_CONFIG.copy()
            if config_path:
                logger.warning(f"Configuration file not found at {config_path}. Using defaults.")

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self.config.get(key, default)


class PipelineOrchestrator:
    """Orchestrates the complete transformation pipeline."""

    def __init__(self, config: TransformationConfig, output_dir: Path):
        """Initialize the orchestrator with configuration."""
        self.config = config
        self.output_dir = output_dir
        self.console = Console()

        # Initialize registries and components
        self._init_parsers()
        self._init_normalizers()
        self._init_strategies()
        self._init_projector()
        self._init_validator()

    def _init_parsers(self):
        """Initialize parser registry."""
        self.parser_registry = ParserRegistry()
        self.parser_registry.register("csv", CSVParser)
        self.parser_registry.register("pdf", ResumeParser)
        self.parser_registry.register("txt", PlainTextParser)
        logger.info(f"Registered parsers: {self.parser_registry.list_supported_formats()}")

    def _init_normalizers(self):
        """Initialize normalizer registry."""
        self.normalizer_registry = NormalizerRegistry()
        logger.info("Normalizer registry initialized (auto-loaded all normalizers)")

    def _init_strategies(self):
        """Initialize merge strategy registry."""
        self.strategy_registry = StrategyRegistry()

        # Register all available strategies
        self.strategy_registry.register_strategy("source_priority", SourcePriorityStrategy(
            self.config.get("source_priority_order", ["resume.pdf", "recruiter.csv", "linkedin.json"])
        ))
        self.strategy_registry.register_strategy("agreement", AgreementStrategy())
        self.strategy_registry.register_strategy("highest_confidence", HighestConfidenceStrategy())
        self.strategy_registry.register_strategy("recency", RecencyStrategy())

        # Assign strategies to fields from configuration
        strategies_config = self.config.get("merge_strategies", {})
        for field_name, strategy_name in strategies_config.items():
            self.strategy_registry.assign_strategy_to_field(field_name, strategy_name)

        logger.info(f"Configured merge strategies for {len(strategies_config)} fields")

    def _init_projector(self):
        """Initialize projection engine."""
        self.projector = ProjectionEngine()
        logger.info(f"Available projections: {list(self.projector.list_projections().keys())}")

    def _init_validator(self):
        """Initialize output validator."""
        self.validator = OutputValidator()

        # Load schemas from schemas directory
        schemas_dir = Path(__file__).parent.parent / "schemas"
        schema_files = {
            "candidate_minimal_v1": "candidate_minimal_v1.json",
            "candidate_standard_v1": "candidate_standard_v1.json",
            "candidate_detailed_v1": "candidate_detailed_v1.json",
            "candidate_flat_v1": "candidate_flat_v1.json",
        }

        for schema_name, filename in schema_files.items():
            schema_path = schemas_dir / filename
            if schema_path.exists():
                try:
                    self.validator.load_schema_from_file(schema_name, str(schema_path))
                except Exception as e:
                    logger.warning(f"Failed to load schema {schema_name}: {e}")

        logger.info(f"Loaded {len(self.validator.list_schemas())} validation schemas")

    def parse_inputs(self, input_dir: Path) -> List[CandidateFragment]:
        """Parse all input files in input directory."""
        fragments = []

        if not input_dir.exists():
            logger.error(f"Input directory not found: {input_dir}")
            return fragments

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        ) as progress:
            task = progress.add_task("Parsing input files...", total=None)

            # Process each input file
            for input_file in sorted(input_dir.glob("*")):
                if input_file.is_dir():
                    continue

                try:
                    file_ext = input_file.suffix.lstrip(".")
                    if not self.parser_registry.is_supported(file_ext):
                        logger.warning(f"Unsupported file format: {input_file.name}")
                        continue

                    parser = self.parser_registry.get_parser(file_ext)
                    logger.info(f"Parsing {input_file.name} with {parser.__class__.__name__}")

                    parsed_fragments = parser.parse(str(input_file))
                    fragments.extend(parsed_fragments)
                    logger.info(f"Extracted {len(parsed_fragments)} fragments from {input_file.name}")

                except Exception as e:
                    logger.error(f"Error parsing {input_file.name}: {e}")

        return fragments

    def merge_fragments(self, fragments: List[CandidateFragment]) -> List[CanonicalCandidate]:
        """Merge candidate fragments into canonical candidates."""
        if not fragments:
            logger.warning("No fragments to merge")
            return []

        merger = CandidateMerger(self.strategy_registry, ConfidenceCalculator())

        # Group fragments by candidate identity (simplified: group by full_name)
        fragment_groups: Dict[str, List[CandidateFragment]] = {}
        for fragment in fragments:
            key = fragment.full_name
            if key not in fragment_groups:
                fragment_groups[key] = []
            fragment_groups[key].append(fragment)

        candidates = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        ) as progress:
            task = progress.add_task("Merging fragments...", total=len(fragment_groups))

            for group_key, group_fragments in fragment_groups.items():
                try:
                    merged = merger.merge(group_fragments)
                    candidates.append(merged)
                    logger.info(f"Merged {len(group_fragments)} fragments for {merged.full_name}")
                except Exception as e:
                    logger.error(f"Error merging fragments for {group_key}: {e}")
                progress.update(task, advance=1)

        return candidates

    def project_and_validate(self, candidates: List[CanonicalCandidate]) -> Dict[str, List[Dict[str, Any]]]:
        """Project candidates to output schemas and validate."""
        output_projections = self.config.get("output_projections", ["standard"])
        validate = self.config.get("validate_output", True)

        results = {}
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        ) as progress:
            task = progress.add_task("Projecting and validating...", total=len(candidates) * len(output_projections))

            for candidate in candidates:
                for projection_name in output_projections:
                    try:
                        # Project to output schema
                        projected = self.projector.project(candidate, projection_name)

                        # Validate if enabled
                        if validate:
                            schema_name = f"candidate_{projection_name}_v1"
                            result = self.validator.validate(projected, schema_name)
                            if not result.is_valid:
                                logger.warning(
                                    f"Validation failed for {candidate.full_name} ({projection_name}): "
                                    f"{len(result.errors)} errors"
                                )
                            else:
                                logger.debug(f"Validation passed for {candidate.full_name} ({projection_name})")

                        # Store result
                        if projection_name not in results:
                            results[projection_name] = []
                        results[projection_name].append(projected)

                    except Exception as e:
                        logger.error(f"Error projecting {candidate.full_name} to {projection_name}: {e}")

                    progress.update(task, advance=1)

        return results

    def write_outputs(self, results: Dict[str, List[Dict[str, Any]]]):
        """Write output files to output directory."""
        self.output_dir.mkdir(exist_ok=True)

        for projection_name, candidates in results.items():
            output_file = self.output_dir / f"candidates_{projection_name}.json"
            try:
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(candidates, f, indent=2, default=str)
                logger.info(f"Wrote {len(candidates)} candidates to {output_file}")
            except Exception as e:
                logger.error(f"Error writing output to {output_file}: {e}")

    def run(self, input_dir: Path):
        """Execute the complete transformation pipeline."""
        self.console.print(Panel.fit(
            "[bold cyan]Candidate Data Transformation Engine[/bold cyan]",
            border_style="cyan"
        ))

        # Step 1: Parse inputs
        self.console.print("\n[bold]Step 1: Parsing Input Files[/bold]")
        fragments = self.parse_inputs(input_dir)
        self.console.print(f"[green]✓[/green] Parsed {len(fragments)} fragments from input directory")

        if not fragments:
            self.console.print("[yellow]Warning: No fragments parsed. Exiting.[/yellow]")
            return

        # Step 2: Merge fragments
        self.console.print("\n[bold]Step 2: Merging Fragments[/bold]")
        candidates = self.merge_fragments(fragments)
        self.console.print(f"[green]✓[/green] Merged {len(candidates)} canonical candidates")

        if not candidates:
            self.console.print("[yellow]Warning: No candidates merged. Exiting.[/yellow]")
            return

        # Step 3: Project and validate
        self.console.print("\n[bold]Step 3: Projecting and Validating[/bold]")
        results = self.project_and_validate(candidates)
        self.console.print(f"[green]✓[/green] Projected to {len(results)} output schemas")

        # Step 4: Write outputs
        self.console.print("\n[bold]Step 4: Writing Output Files[/bold]")
        self.write_outputs(results)
        self.console.print(f"[green]✓[/green] Output files written to {self.output_dir}")

        # Summary
        self.console.print("\n[bold]Transformation Complete[/bold]")
        summary_table = Table(title="Pipeline Summary")
        summary_table.add_column("Stage", style="cyan")
        summary_table.add_column("Count", style="green")
        summary_table.add_row("Input Fragments", str(len(fragments)))
        summary_table.add_row("Merged Candidates", str(len(candidates)))
        summary_table.add_row("Output Schemas", str(len(results)))
        self.console.print(summary_table)


def main():
    """Main entry point."""
    # Force UTF-8 output on Windows so rich/logging don't crash on
    # non-ASCII characters extracted from PDFs
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Transform candidate data from multiple sources into a unified profile",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main
  python -m src.main --input input --output output --config config.json
  python -m src.main --verbose
        """
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=Path("input"),
        help="Input directory containing candidate data files (default: input)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output"),
        help="Output directory for transformed candidates (default: output)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Configuration file (JSON) for pipeline settings",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        # Load configuration
        config = TransformationConfig(args.config)

        # Create orchestrator and run pipeline
        orchestrator = PipelineOrchestrator(config, args.output)
        orchestrator.run(args.input)

    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
