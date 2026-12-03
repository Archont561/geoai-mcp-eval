"""Shared single-session runtime state for the Experiment Plugin."""

from __future__ import annotations

from typing import Any

from experiment_plugin.session import _session as baseline

DEFAULT_TASK_ID = "prep-axis-order-001"
SESSION_KEY = "session"
RESOURCES_KEY = "resources"

# Single active session: one user on one desktop host at a time.
ACTIVE: dict[str, baseline.HumanBaselineSession | None] = {SESSION_KEY: None}

# Most recent terminal session (ended or abandoned), kept visible in Logs/Export.
LAST: dict[str, baseline.HumanBaselineSession | None] = {SESSION_KEY: None}

# Mutable holder for active session resources (avoids module-level `global` statements).
RUNTIME: dict[str, Any] = {RESOURCES_KEY: None}
