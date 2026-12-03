"""Typed configuration-backed CLI option defaults."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from experiment.domain.config import ExperimentConfig


@dataclass(frozen=True)
class CliDefaults:
    """Configuration and the task roots used by the command groups."""

    config: ExperimentConfig
    task_root: Path
    run_task_root: Path

    def run_map(self) -> dict[str, Any]:
        """Defaults shared by paradigm runs."""
        cfg = self.config
        return {
            "root": self.run_task_root,
            "driver": cfg.experiment.default_driver.value,
            "backend": cfg.experiment.default_backend,
            "repetitions": cfg.experiment.default_repetitions,
            "max_cell_tokens": cfg.runner.max_cell_tokens,
            "use_cache": cfg.experiment.use_llm_cache,
        }

    def as_default_map(self) -> dict[str, Any]:
        """Map Click command and parameter names to configured defaults."""
        cfg = self.config
        run = self.run_map()
        enforced = {**run, "enforce": cfg.experiment.default_enforce.value}
        return {
            "tasks": {name: {"root": self.task_root} for name in ("ls", "show", "validate")},
            "score": {name: {"root": self.task_root} for name in ("rescore", "determinism")},
            "run": {
                "mcp": enforced.copy(),
                "automated": enforced.copy(),
                "codegen": run,
                "check-wiring": {"root": self.run_task_root},
            },
            "archive": {
                "pack": {
                    "fail_on_missing": cfg.archive.fail_on_missing,
                    "skip_oracle": cfg.archive.skip_oracle,
                    "stage": cfg.experiment.default_stage.value,
                }
            },
            "env": {
                "backend-check": {"poll_timeout_s": cfg.backend_check.poll_timeout_s},
                "qgis": {"run": {"timeout_s": cfg.qgis.timeout_s}},
            },
        }


def merge_default_maps(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    """Overlay the caller's nested map without mutating either input."""
    result = base.copy()
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge_default_maps(result[key], value)
        else:
            result[key] = value
    return result
