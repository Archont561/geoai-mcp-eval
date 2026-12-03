"""Helpers for command output."""

from __future__ import annotations

from pathlib import Path


def task_json_rows(suite_tasks: list) -> list[dict]:
    return [
        {
            "id": task.id,
            "family": task.family,
            "tier": task.difficulty_rubric.tier,
            "expressible": task.difficulty_rubric.expressible,
            "contamination": task.provenance.contamination,
            "assertions": len(task.oracle.assertions),
            "required_traps": list(task.required_traps),
        }
        for task in suite_tasks
    ]


def task_detail_payload(path: Path, task: object) -> dict[str, object]:
    return {
        "file": path.name,
        "id": task.id,
        "title": task.title,
        "family": task.family,
        "tier": task.difficulty_rubric.tier,
        "expressible": task.difficulty_rubric.expressible,
        "contamination": task.provenance.contamination,
        "fixture_input": task.fixture_input,
        "required_traps": list(task.required_traps),
        "human_baseline_status": task.human_baseline.status,
        "prompt": task.prompt,
        "assertions": [dict(a) for a in task.oracle.assertions],
    }
