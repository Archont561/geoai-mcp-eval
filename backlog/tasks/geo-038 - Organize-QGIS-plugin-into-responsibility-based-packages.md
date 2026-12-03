---
id: GEO-038
title: Organize QGIS plugin into responsibility-based packages
status: To Do
assignee: []
created_date: '2026-12-03T14:36:00Z'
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
- [ ] #1 Inventory externally supported imports, CLI and entry points before moving modules; choose package boundaries based on actual dependencies and document any compatibility decision.
- [ ] #2 Group cohesive modules into semantic packages, update internal imports and maintain supported public imports and CLI behavior with deliberate compatibility exports where needed; keep experiment_plugin.plugin:app working.
- [ ] #3 Update and verify import-linter contracts for relocated modules so core logic remains independent of QGIS, Qt and qgis_sdk; avoid new dependency cycles.
- [ ] #4 Preserve session, host observation, UI, review and research evidence semantics; existing focused and BDD tests pass without reduced coverage.
- [ ] #5 Run architecture checks and the full repository quality gate; build and inspect the QGIS plugin artifact for all relocated packages and verify the configured entry point is loadable.
<!-- AC:END -->
