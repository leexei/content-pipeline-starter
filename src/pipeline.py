"""
Content Pipeline Orchestrator

A generic, pluggable pipeline for automated content generation and publishing.
Each phase is independently configurable and can be extended or replaced.
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class PipelineStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PhaseResult:
    """Result of a single pipeline phase execution."""

    phase_name: str
    status: PipelineStatus
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    duration_ms: float = 0.0


class Phase(ABC):
    """Base class for pipeline phases. Subclass and implement execute()."""

    @abstractmethod
    def execute(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Process content and return the modified content dict.

        Args:
            content: The content payload being processed through the pipeline.

        Returns:
            Modified content dict to pass to the next phase.

        Raises:
            PhaseError: If the phase encounters a non-retryable error.
        """
        ...


class PhaseError(Exception):
    """Raised when a phase encounters a non-retryable error."""

    def __init__(self, message: str, phase_name: str = ""):
        self.phase_name = phase_name
        super().__init__(message)


class RetryableError(Exception):
    """Raised when a phase encounters a transient, retryable error."""

    pass


# ---------------------------------------------------------------------------
# Built-in phases
# ---------------------------------------------------------------------------


class IngestPhase(Phase):
    """Validate and normalize incoming content."""

    REQUIRED_FIELDS = {"title", "platforms"}

    def execute(self, content: dict[str, Any]) -> dict[str, Any]:
        missing = self.REQUIRED_FIELDS - set(content.keys())
        if missing:
            raise PhaseError(
                f"Missing required fields: {missing}", phase_name="ingest"
            )

        content.setdefault("hashtags", [])
        content.setdefault("body", "")
        content.setdefault("media_path", None)
        content["_ingested_at"] = time.time()

        logger.info("Ingest complete: title=%s, platforms=%s",
                     content["title"], content["platforms"])
        return content


class TransformPhase(Phase):
    """Apply text transformations (truncation, formatting, etc.)."""

    def execute(self, content: dict[str, Any]) -> dict[str, Any]:
        # Example: strip whitespace, normalize line breaks
        content["body"] = content["body"].strip()
        content["title"] = content["title"].strip()

        # Build per-platform caption variants
        content["captions"] = {}
        for platform in content["platforms"]:
            caption = self._build_caption(content, platform)
            content["captions"][platform] = caption

        logger.info("Transform complete: %d platform caption(s) built",
                     len(content["captions"]))
        return content

    @staticmethod
    def _build_caption(content: dict[str, Any], platform: str) -> str:
        """Build a caption string for a specific platform."""
        parts = [content["body"]]
        if content.get("hashtags"):
            parts.append(" ".join(content["hashtags"]))
        return "\n\n".join(parts)


class GenerateVisualsPhase(Phase):
    """Generate or process visual assets (images, thumbnails, etc.).

    Override this phase to integrate with image generation APIs.
    """

    def execute(self, content: dict[str, Any]) -> dict[str, Any]:
        if content.get("media_path"):
            logger.info("Media already provided: %s", content["media_path"])
        else:
            logger.info("No media provided; skipping visual generation")

        content["_visuals_ready"] = True
        return content


class QualityCheckPhase(Phase):
    """Run quality gate checks. Delegates to quality_gate module."""

    def execute(self, content: dict[str, Any]) -> dict[str, Any]:
        from src.quality_gate import QualityGate

        gate = QualityGate()
        result = gate.check(content)

        if not result["passed"]:
            issues = "; ".join(result["issues"])
            raise PhaseError(
                f"Quality gate FAILED: {issues}", phase_name="quality_check"
            )

        content["_quality_result"] = result
        logger.info("Quality gate PASSED")
        return content


class PublishPhase(Phase):
    """Publish content to configured platforms."""

    def __init__(self) -> None:
        self._publishers: dict[str, Any] = {}

    def register_publisher(self, platform: str, publisher: Any) -> None:
        """Register a publisher instance for a platform."""
        self._publishers[platform] = publisher

    def execute(self, content: dict[str, Any]) -> dict[str, Any]:
        results = {}
        for platform in content["platforms"]:
            publisher = self._publishers.get(platform)
            if publisher is None:
                logger.warning("No publisher registered for '%s'; skipping", platform)
                results[platform] = {"status": "skipped", "reason": "no publisher"}
                continue

            try:
                pub_result = publisher.publish(content)
                results[platform] = {"status": "success", **pub_result}
                logger.info("Published to %s", platform)
            except Exception as exc:
                results[platform] = {"status": "failed", "error": str(exc)}
                logger.error("Failed to publish to %s: %s", platform, exc)

        content["_publish_results"] = results
        return content


# ---------------------------------------------------------------------------
# Pipeline orchestrator
# ---------------------------------------------------------------------------

@dataclass
class _PhaseEntry:
    name: str
    phase: Phase
    max_retries: int = 3
    backoff_base: float = 1.0


class Pipeline:
    """
    Orchestrates content through a series of phases.

    Default pipeline: ingest -> transform -> generate_visuals -> quality_check -> publish

    Phases can be added, removed, or reordered.
    """

    def __init__(self, max_retries: int = 3, backoff_base: float = 1.0) -> None:
        self._phases: list[_PhaseEntry] = []
        self._max_retries = max_retries
        self._backoff_base = backoff_base
        self._results: list[PhaseResult] = []

        # Register default phases
        self._register_defaults()

    def _register_defaults(self) -> None:
        self.add_phase("ingest", IngestPhase())
        self.add_phase("transform", TransformPhase())
        self.add_phase("generate_visuals", GenerateVisualsPhase())
        self.add_phase("quality_check", QualityCheckPhase())
        self.add_phase("publish", PublishPhase())

    def add_phase(
        self,
        name: str,
        phase: Phase,
        *,
        after: str | None = None,
        max_retries: int | None = None,
    ) -> None:
        """Add a phase to the pipeline.

        Args:
            name: Unique name for the phase.
            phase: Phase instance.
            after: Insert after this phase name. Appends to end if None.
            max_retries: Override default max retries for this phase.
        """
        entry = _PhaseEntry(
            name=name,
            phase=phase,
            max_retries=max_retries if max_retries is not None else self._max_retries,
            backoff_base=self._backoff_base,
        )

        if after is not None:
            for i, existing in enumerate(self._phases):
                if existing.name == after:
                    self._phases.insert(i + 1, entry)
                    return
            raise ValueError(f"Phase '{after}' not found in pipeline")

        self._phases.append(entry)

    def remove_phase(self, name: str) -> None:
        """Remove a phase by name."""
        self._phases = [p for p in self._phases if p.name != name]

    def run(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Execute the full pipeline on the given content.

        Args:
            content: The content payload to process.

        Returns:
            The content dict after all phases, with metadata attached.
        """
        self._results = []
        logger.info("Pipeline started with %d phase(s)", len(self._phases))

        for entry in self._phases:
            result = self._run_phase(entry, content)
            self._results.append(result)

            if result.status == PipelineStatus.FAILED:
                logger.error("Pipeline aborted at phase '%s': %s",
                             entry.name, result.error)
                content["_pipeline_status"] = "failed"
                content["_pipeline_results"] = self._results
                return content

            content = result.data

        content["_pipeline_status"] = "success"
        content["_pipeline_results"] = self._results
        logger.info("Pipeline completed successfully")
        return content

    def _run_phase(self, entry: _PhaseEntry, content: dict[str, Any]) -> PhaseResult:
        """Execute a single phase with retry logic."""
        last_error = None

        for attempt in range(1, entry.max_retries + 1):
            start = time.monotonic()
            try:
                result_data = entry.phase.execute(dict(content))
                elapsed = (time.monotonic() - start) * 1000
                return PhaseResult(
                    phase_name=entry.name,
                    status=PipelineStatus.SUCCESS,
                    data=result_data,
                    duration_ms=elapsed,
                )

            except RetryableError as exc:
                elapsed = (time.monotonic() - start) * 1000
                last_error = str(exc)
                if attempt < entry.max_retries:
                    wait = entry.backoff_base * (2 ** (attempt - 1))
                    logger.warning(
                        "Phase '%s' attempt %d/%d failed (retryable): %s. "
                        "Retrying in %.1fs...",
                        entry.name, attempt, entry.max_retries, exc, wait,
                    )
                    time.sleep(wait)

            except (PhaseError, Exception) as exc:
                elapsed = (time.monotonic() - start) * 1000
                return PhaseResult(
                    phase_name=entry.name,
                    status=PipelineStatus.FAILED,
                    data=content,
                    error=str(exc),
                    duration_ms=elapsed,
                )

        return PhaseResult(
            phase_name=entry.name,
            status=PipelineStatus.FAILED,
            data=content,
            error=f"Max retries ({entry.max_retries}) exceeded: {last_error}",
        )
