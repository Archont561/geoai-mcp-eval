"""Canonical tool-call output shared by provider-specific response adapters."""

import json
from collections.abc import Callable
from typing import Any


def normalize_tool_calls(
    raw_calls: Any, as_mapping: Callable[[Any], dict[str, Any]]
) -> list[dict[str, Any]]:
    """Normalize incoming calls using the provider's own SDK conversion policy."""
    if not isinstance(raw_calls, list):
        return []
    out: list[dict[str, Any]] = []
    for idx, call in enumerate(raw_calls, start=1):
        call_dict = as_mapping(call)
        func = as_mapping(call_dict.get("function"))
        name = str(func.get("name") or "")
        args = func.get("arguments")
        raw_args = args if isinstance(args, str) else json.dumps(args or {}, sort_keys=True)
        out.append(
            {
                "id": str(call_dict.get("id") or f"call_{idx}_{name}"),
                "type": "function",
                "function": {"name": name, "arguments": raw_args},
            }
        )
    return out
