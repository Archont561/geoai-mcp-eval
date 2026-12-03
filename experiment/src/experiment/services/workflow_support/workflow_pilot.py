"""Pilot trial execution helper backing ``workflow.run_workflow_cell(stage="pilot")``."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from experiment.adapters import paths
from experiment.adapters.providers import backends
from experiment.adapters.providers import ollama as ollama_adapter
from experiment.adapters.runtime.harness_io import append_transcript
from experiment.adapters.storage import run_store
from experiment.adapters.tasks.task_repository import find_task_file, load_task
from experiment.domain.backend import DEFAULT_WORKFLOW_MODEL
from experiment.domain.run import Arm, Driver
from experiment.services import runs as runs_service
from experiment.services.runners.ports import TrialRequest

OLLAMA_API = ollama_adapter.DEFAULT_BASE_URL


class WorkflowCellSpec(BaseModel):
    """Parameters for one workflow trial execution."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    arm: Arm
    task_id: str
    repetition: int = Field(default=1, ge=1)
    stage: Literal["smoke", "pilot"] = "smoke"
    enforce: Literal["N1", "N2", "N3", "N4"] = "N3"
    model: str = DEFAULT_WORKFLOW_MODEL
    run_id: str = ""
    use_cache: bool = False


def resolve_pilot_digest(ollama_bin: str, model: str) -> str | None:
    """Return the local Ollama model digest, pulling the model first if missing."""
    digest = ollama_adapter.list_model_digest(ollama_bin, model, base_url=OLLAMA_API)
    if digest and digest != "unknown":
        return digest
    rc = ollama_adapter.pull_model(ollama_bin, model)
    if rc != 0:
        raise RuntimeError(f"ollama pull {model} failed (exit {rc})")
    refreshed = ollama_adapter.list_model_digest(ollama_bin, model, base_url=OLLAMA_API)
    return refreshed if refreshed and refreshed != "unknown" else None


def _build_pilot_request(
    repo_root: Path,
    cell_dir: Path,
    spec: WorkflowCellSpec,
    run_id: str,
    digest: str | None,
) -> TrialRequest:
    task_path = find_task_file(paths.tasks_root(repo_root), spec.task_id)
    profile = backends.resolve_profile(backends.LOCAL_BACKEND, host=OLLAMA_API, model=spec.model)
    return TrialRequest(
        task_path=task_path,
        task=load_task(task_path),
        arm=spec.arm,
        driver=Driver.OLLAMA,
        cell=cell_dir,
        model=profile.model,
        host=str(profile.base_url),
        run_id=run_id,
        profile=profile,
        backend_id=backends.LOCAL_BACKEND,
        model_digest=digest,
        use_cache=spec.use_cache,
        cache_dir=(repo_root / ".cache" / "llm") if spec.use_cache else None,
        enforce=spec.enforce,
        repetition=spec.repetition,
    )


def execute_pilot_cell(
    repo_root: Path,
    cell_dir: Path,
    spec: WorkflowCellSpec,
    base: dict[str, object],
    ollama_bin: str,
) -> dict[str, object]:
    """Run one pilot trial through ``runs.run_trial`` and return its manifest payload."""
    digest = resolve_pilot_digest(ollama_bin, spec.model)
    append_transcript(cell_dir, {"role": "meta", **base, "model_digest": digest})
    req = _build_pilot_request(repo_root, cell_dir, spec, str(base["run_id"]), digest)
    result = runs_service.run_trial(req)
    return {
        **base,
        "status": result["status"],
        "oracle_passed": result["oracle_passed"],
        "model_digest": digest,
        "usage": result["usage"],
        "wall_s": result["wall_s"],
        "error": result["error"],
        "artifacts": run_store.artifact_hashes(cell_dir),
    }
