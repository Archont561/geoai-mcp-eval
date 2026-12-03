"""Execute and measure a trial through injected runtime operations."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict

from experiment.domain.cache_key import CacheStats
from experiment.domain.run import (
    EnforcementLevel,
    TokenUsage,
    TrialKey,
    TrialMeasurement,
    arm_to_paradigm,
)
from experiment.domain.usage import TokenCapExceededError, UsageAccumulator
from experiment.services.runners.ports import CellRequest

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TrialEconomics:
    """Wall time and token usage supplied to trial measurement."""

    wall_s: float
    usage: TokenUsage


class TrialOperations(Protocol):
    """Operations required for executing, scoring and persisting a trial."""

    def time(self) -> float:
        """Read the clock in seconds."""

    def driver(self, request: CellRequest) -> Callable[[CellRequest], None] | None:
        """Select a driver for the request."""

    def append_transcript(self, cell: Path, record: dict[str, Any]) -> None:
        """Append a trial event."""

    def score(self, task_path: Path, cell: Path) -> dict[str, Any]:
        """Score the trial artifacts."""

    def measure(
        self, task_path: Path, cell: Path, key: TrialKey, economics: TrialEconomics
    ) -> TrialMeasurement:
        """Measure the trial artifacts."""

    def enforcement(self, value: str) -> EnforcementLevel:
        """Parse the selected enforcement level."""

    def write(self, path: Path, document: dict[str, Any]) -> None:
        """Write the score and measurement."""

    def model_label(self, driver: str, model: str) -> str:
        """Return the displayed model identifier."""


class CellOutcome(BaseModel):
    """Result of executing a trial driver."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    status: str
    error: str | None
    abort_reason: str | None
    wall_s: float


def _execute_driver(req: CellRequest, ops: TrialOperations) -> CellOutcome:
    started = ops.time()
    driver = ops.driver(req)
    if driver is None:
        error = f"unknown driver/arm {req.driver}/{req.arm}"
        ops.append_transcript(req.cell, {"role": "harness", "content": f"trial error: {error}"})
        return CellOutcome(
            status="error", error=error, abort_reason=None, wall_s=round(ops.time() - started, 2)
        )
    try:
        driver(req)
        return CellOutcome(
            status="ok", error=None, abort_reason=None, wall_s=round(ops.time() - started, 2)
        )
    except TokenCapExceededError as exc:
        return CellOutcome(
            status="aborted",
            error=str(exc),
            abort_reason=exc.reason,
            wall_s=round(ops.time() - started, 2),
        )
    except Exception as exc:
        _logger.debug("Trial driver failed", exc_info=True)
        ops.append_transcript(req.cell, {"role": "harness", "content": f"trial error: {exc}"})
        return CellOutcome(
            status="error", error=str(exc), abort_reason=None, wall_s=round(ops.time() - started, 2)
        )


def _metadata(
    req: CellRequest,
    outcome: CellOutcome,
    score: dict[str, Any],
    usage: dict[str, Any],
    ops: TrialOperations,
) -> dict[str, Any]:
    cache = req.cache_stats or CacheStats()
    return {
        "run_id": req.run_id,
        "task": req.task.id,
        "arm": req.arm,
        "repetition": req.repetition,
        "driver": req.driver,
        "model": ops.model_label(req.driver, req.model),
        "model_digest": req.model_digest,
        "cache_hit": cache.all_hit,
        "cache_hits": cache.hits,
        "cache_misses": cache.misses,
        "status": outcome.status,
        "error": outcome.error,
        "abort_reason": outcome.abort_reason,
        "wall_s": outcome.wall_s,
        "oracle_passed": score["passed"],
        "usage": usage,
        "prototype": True,
    }


def _trial_key(req: CellRequest, ops: TrialOperations) -> TrialKey:
    paradigm = arm_to_paradigm(req.arm)
    enforcement: EnforcementLevel = (
        ops.enforcement(req.enforce) if paradigm == "typed_mcp" else "none"
    )
    return TrialKey(
        task_id=req.task.id,
        paradigm=paradigm,
        enforcement_level=enforcement,
        repetition=req.repetition,
    )


def run_trial(req: CellRequest, ops: TrialOperations) -> dict[str, Any]:
    """Run one trial with explicit clock, runner, storage and oracle dependencies."""
    accumulator = req.usage or UsageAccumulator(max_cell_tokens=req.max_cell_tokens)
    active = req.model_copy(
        update={"usage": accumulator, "cache_stats": req.cache_stats or CacheStats()}
    )
    outcome = _execute_driver(active, ops)
    usage = accumulator.to_summary()
    ops.append_transcript(
        active.cell, {"role": "harness", "event": "usage_summary", "usage": usage}
    )
    score = ops.score(active.task_path, active.cell)
    meta = _metadata(active, outcome, score, usage, ops)
    measurement = ops.measure(
        active.task_path,
        active.cell,
        _trial_key(active, ops),
        TrialEconomics(outcome.wall_s, accumulator.to_token_usage()),
    )
    serialized = measurement.model_dump(mode="json")
    ops.write(active.cell / "score.json", {**score, "meta": meta, "measurement": serialized})
    return {**meta, "checks": score["checks"], "measurement": serialized}
