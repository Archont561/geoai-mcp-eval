"""Run-level orchestration over supplied task and trial operations."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict

from experiment.domain.task import Task
from experiment.domain.usage import aggregate_run_usage
from experiment.services.reports import RunSummary, TrialSummary
from experiment.services.runners.ports import RunSpec, TrialRequest


class RunContext(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    spec: RunSpec
    output_root: Path
    model_digest: str | None


class CellSelection(BaseModel):
    """Task, arm and repetition selected for a trial."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    task_path: Path
    task: Task
    arm: str
    repetition: int


class CellSetupOperations(Protocol):
    """Operations used to prepare and execute an individual trial."""

    def cell_dir(self, root: Path, task_id: str, arm: str, rep: int) -> Path:
        """Create and return the trial directory."""

    def append_transcript(self, cell: Path, record: dict[str, Any]) -> None:
        """Append the initial trial metadata."""

    def execute_cell(self, request: TrialRequest) -> dict[str, Any]:
        """Execute a prepared trial."""

    def model_label(self, driver: str, model: str) -> str:
        """Return the display model label."""


def _cell_meta_record(
    selected: CellSelection, ctx: RunContext, ops: CellSetupOperations
) -> dict[str, Any]:
    return {
        "role": "meta",
        "task": selected.task.id,
        "arm": selected.arm,
        "repetition": selected.repetition,
        "driver": ctx.spec.driver,
        "model": ops.model_label(ctx.spec.driver, ctx.spec.model),
        "model_digest": ctx.model_digest,
        "use_cache": ctx.spec.use_cache,
        "max_cell_tokens": ctx.spec.max_cell_tokens,
        "prototype": True,
        "required_traps": list(selected.task.required_traps),
    }


def run_one_cell(
    selected: CellSelection, ctx: RunContext, ops: CellSetupOperations
) -> dict[str, Any]:
    """Prepare the cell request and transcript using supplied ports."""
    cell = ops.cell_dir(ctx.output_root, selected.task.id, selected.arm, selected.repetition)
    ops.append_transcript(cell, _cell_meta_record(selected, ctx, ops))
    req = TrialRequest(
        task_path=selected.task_path,
        task=selected.task,
        arm=selected.arm,
        driver=ctx.spec.driver,
        cell=cell,
        model=ctx.spec.model,
        host=ctx.spec.host,
        run_id=ctx.output_root.name,
        profile=ctx.spec.profile,
        max_cell_tokens=ctx.spec.max_cell_tokens,
        backend_id=ctx.spec.backend_id,
        model_digest=ctx.model_digest,
        use_cache=ctx.spec.use_cache,
        cache_dir=ctx.spec.cache_dir,
        enforce=ctx.spec.enforce,
        repetition=selected.repetition,
    )
    return ops.execute_cell(req)


class RunOperations(Protocol):
    """Operations needed to enumerate and execute trials for one run."""

    def now(self) -> datetime:
        """Return the current time."""

    def write(self, path: Path, document: dict[str, Any]) -> None:
        """Write a run artifact."""

    def model_label(self, driver: str, model: str) -> str:
        """Return the display model label."""

    def discover_tasks(self, root: Path) -> list[Path]:
        """List task definitions in execution order."""

    def load_task(self, path: Path) -> Task:
        """Load one task definition."""

    def run_trial(self, path: Path, task: Task, arm: str, repetition: int) -> dict[str, Any]:
        """Execute and measure one trial."""


def execute_trials(root: Path, spec: RunSpec, operations: RunOperations) -> list[dict[str, Any]]:
    """Execute selected tasks in task, arm, repetition order; propagate setup errors."""
    cells = []
    for path in operations.discover_tasks(root):
        task = operations.load_task(path)
        if spec.task_ids and task.id not in spec.task_ids:
            continue
        for arm in spec.arms:
            for repetition in range(1, spec.repetitions + 1):
                cells.append(operations.run_trial(path, task, arm, repetition))
    return cells


def _run_totals(cells: list[dict[str, Any]], run_usage: dict[str, Any]) -> dict[str, Any]:
    return {
        "cells": len(cells),
        "passed": sum(1 for c in cells if c["oracle_passed"]),
        "aborted": sum(1 for c in cells if c["status"] == "aborted"),
        "errored": sum(1 for c in cells if c["status"] == "error"),
        "cache_hits": sum(int(c.get("cache_hits") or 0) for c in cells),
        "cache_misses": sum(int(c.get("cache_misses") or 0) for c in cells),
        "usage": run_usage,
    }


class _RunExecution:
    """Bind run context and operations for summary and manifest writing."""

    def __init__(self, context: RunContext, operations: RunOperations) -> None:
        self.context = context
        self.operations = operations

    def _write_manifest(
        self, cells: list[dict[str, Any]], run_usage: dict[str, Any], generated_at: str
    ) -> dict[str, Any]:
        ctx, operations = self.context, self.operations
        manifest = {
            "manifest_version": 1,
            "run_id": ctx.output_root.name,
            "prototype": True,
            "generated_at": generated_at,
            "driver": ctx.spec.driver,
            "backend_id": ctx.spec.backend_id,
            "model": operations.model_label(ctx.spec.driver, ctx.spec.model),
            "model_digest": ctx.model_digest,
            "use_cache": ctx.spec.use_cache,
            "host": ctx.spec.host,
            "arms": list(ctx.spec.arms),
            "task_ids": sorted({cell["task"] for cell in cells}),
            "max_cell_tokens": ctx.spec.max_cell_tokens,
            "totals": _run_totals(cells, run_usage),
        }
        operations.write(ctx.output_root / "manifest.json", manifest)
        return manifest

    def _write_summary(self, cells: list[dict[str, Any]]) -> RunSummary:
        ctx, operations = self.context, self.operations
        generated_at = operations.now().isoformat()
        run_usage = aggregate_run_usage([cell.get("usage") or {} for cell in cells])
        typed_cells = tuple(TrialSummary.from_mapping(cell) for cell in cells)
        summary = RunSummary(
            run_id=ctx.output_root.name,
            prototype=True,
            driver=ctx.spec.driver,
            backend_id=ctx.spec.backend_id,
            model=operations.model_label(ctx.spec.driver, ctx.spec.model),
            model_digest=ctx.model_digest,
            use_cache=ctx.spec.use_cache,
            generated_at=generated_at,
            max_cell_tokens=ctx.spec.max_cell_tokens,
            usage=run_usage,
            cells=typed_cells,
            passed=sum(1 for cell in typed_cells if cell.oracle_passed),
            total=len(typed_cells),
        )
        operations.write(ctx.output_root / "summary.json", summary.to_dict())
        self._write_manifest(cells, run_usage, generated_at)
        return summary

    def execute(self, root: Path) -> RunSummary:
        cells = execute_trials(root, self.context.spec, self.operations)
        return self._write_summary(cells)


def execute_run(root: Path, ctx: RunContext, operations: RunOperations) -> RunSummary:
    """Execute trials and persist the run summary and manifest."""
    return _RunExecution(ctx, operations).execute(root)
