---
id: GEO-033
title: Make experiment workflow errors and resource ownership explicit
status: Done
assignee: []
created_date: '2026-12-03T09:59:00Z'
updated_date: '2026-12-03T11:41:00Z'
labels:
  - architecture
  - experiment
  - reliability
dependencies:
  - GEO-031
  - GEO-032
references:
  - experiment/src/experiment/services/runners/ollama.py
  - experiment/src/experiment/services/runners/ports.py
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Harden resource and failure boundaries for the migrated experiment workflows. Use normal Python exceptions and context managers; map expected errors at presentation boundaries without hiding unexpected errors or changing existing user-facing exit behavior.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Document and implement ownership and deterministic cleanup of MCP sessions, model clients, caches and subprocess resources on success, failure and cancellation where supported.
- [x] #2 Expected workflow failures have explicit application-level semantics and CLI mappings while unexpected failures remain diagnosable; existing exit codes remain compatible.
- [x] #3 Tests exercise failed acquisition, mid-workflow failure and cleanup paths with fakes and cover the public CLI boundary; full checks pass.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Documented ownership and bounded shutdown limitations; delayed owned chat acquisition and hardened MCP startup, interruption, worker failure and pending-call cleanup. Cache, sandbox, subprocess timeout and owned/injected runner lifecycles have tests. Trial abort/error semantics and CLI mappings remain compatible; unexpected failures propagate or retain debug tracebacks. Full checks pass.
<!-- SECTION:NOTES:END -->
