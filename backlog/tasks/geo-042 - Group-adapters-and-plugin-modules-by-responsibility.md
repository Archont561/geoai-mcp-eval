---
id: GEO-042
title: Group adapters and plugin modules by responsibility
status: Done
assignee: []
created_date: '2026-12-03T17:05:00Z'
updated_date: '2026-12-03T17:20:00Z'
labels:
  - refactor
  - architecture
dependencies:
  - GEO-041
references:
  - experiment/src/experiment/adapters
  - experiment/tests/adapters
  - experiment-qgis-plugin/experiment_plugin
  - experiment-qgis-plugin/tests
  - pyproject.toml
ordinal: 42000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Organize the experiment adapters and QGIS plugin into cohesive responsibility-based packages, following the service grouping in GEO-041. First inventory actual dependencies and supported entry points; the proposed layout is guidance, not a mandate to create needless packages.

For adapters, consider providers (backend profiles, probes and SDKs), storage (runs, archives, artifacts and cache), tasks (repository and suites), and runtime (harness I/O, subprocesses, SSH and QGIS environment), while retaining the existing MCP package. Keep cross-cutting config and paths, and standalone GitHub workflow and Jenks adapters at the root unless a better dependency-driven grouping emerges.

For the plugin, consider session, review, observation and UI packages; keep plugin.py as the QGIS entry point and composition root and shared I/O at the root. Verify observation and metrics dependencies before grouping them. Preserve standalone review use without requiring eager QGIS imports.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory module dependencies, supported imports and entry points; document the chosen package layout and any internal import path changes, avoiding arbitrary single-file or miscellaneous packages.
- [x] #2 Group cohesive adapters and plugin modules and corresponding tests by responsibility; update internal imports, BDD mappings and architecture contracts without introducing dependency cycles or weakening layer boundaries.
- [x] #3 Preserve CLI and Tasknest behavior, packaged entry points, QGIS plugin loading and session/review behavior, research semantics, and standalone review operation without requiring a QGIS host.
- [x] #4 Run focused unit, property, BDD and architecture tests, verify both packaged artifacts and plugin loading, and pass the full repository quality gate without reducing coverage.
- [x] #5 Keep initializers as re-export-only public façades with explicit `__all__`; expose genuine public APIs directly rather than aliasing private implementation functions to public names, and avoid unnecessary eager imports.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Grouped adapter providers, storage, tasks and runtime while keeping MCP and cross-cutting root modules. Grouped plugin session, review, observation and UI; session and review expose explicit public APIs, and the standalone review module CLI remains available. Migrated tests, BDD coverage mappings, import contracts, artifact validation and documentation. Full quality gate passed: 637 tests and 94.41% coverage; prose passed. Built and validated wheel, sdist and plugin ZIP using available build tools, smoke-tested the installed wheel, standalone review and generated classFactory with a headless host. The locked release environment could not be restored because the sandbox cannot access conda-forge; no real QGIS desktop was available.
<!-- SECTION:NOTES:END -->
