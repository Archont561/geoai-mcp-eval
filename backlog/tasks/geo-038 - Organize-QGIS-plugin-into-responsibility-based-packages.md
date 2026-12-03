---
id: GEO-038
title: Organize QGIS plugin into responsibility-based packages
status: Done
assignee: []
created_date: '2026-12-03T14:36:00Z'
updated_date: '2026-12-03T15:02:00Z'
labels:
  - refactor
  - architecture
dependencies:
  - GEO-036
references:
  - experiment-qgis-plugin/experiment_plugin
  - experiment-qgis-plugin/pyproject.toml
  - pyproject.toml
ordinal: 38000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Reorganize the flat QGIS plugin package into cohesive semantic packages without changing behavior. First inventory runtime, CLI, test and documented import paths and SDK packaging. Candidate groups are session (recorder, session IO, ports, tasks, state), review (service, merge, CLI, processing log), host (observation and version probing), UI (panel), study (metrics), and shared IO; adjust boundaries based on actual dependencies rather than creating packages mechanically. Keep plugin.py as the SDK composition entry point. Work incrementally and avoid opportunistic logic changes.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory externally supported imports, CLI and entry points before moving modules; choose package boundaries based on actual dependencies and document any compatibility decision.
- [x] #2 Group cohesive modules into semantic packages, update internal imports and maintain supported public imports and CLI behavior with deliberate compatibility exports where needed; keep experiment_plugin.plugin:app working.
- [x] #3 Update and verify import-linter contracts for relocated modules so core logic remains independent of QGIS, Qt and qgis_sdk; avoid new dependency cycles.
- [x] #4 Preserve session, host observation, UI, review and research evidence semantics; existing focused and BDD tests pass without reduced coverage.
- [x] #5 Run architecture checks and the full repository quality gate; build and inspect the QGIS plugin artifact for all relocated packages and verify the configured entry point is loadable.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Inventory identified SDK entry point experiment_plugin.plugin:app, public session and review imports, and documented python -m experiment_plugin.review. Preserved those modules and CLI; moved private lifecycle helpers into session_support and review helpers into review_support. Host observation, panel, metrics and shared IO remain top-level cohesive modules; private helper import paths are internal. Updated architecture contracts, mutation tests, documentation, artifact verification and CLI compatibility test. Full offline quality gate: 631 passed, 94.34% coverage. Built plugin with qgis-sdk-tools/runtime 0.11.0 from PyPI, inspected all 18 source modules in ZIP, and loaded the SDK entry point and review CLI from extracted artifact. Locked Pixi release environment build was unavailable because conda.anaconda.org is inaccessible in this sandbox; standalone plugin artifact verification succeeded.
<!-- SECTION:NOTES:END -->
