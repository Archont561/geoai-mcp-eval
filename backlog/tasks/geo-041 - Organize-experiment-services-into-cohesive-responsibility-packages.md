---
id: GEO-041
title: Organize experiment services into cohesive responsibility packages
status: Done
assignee: []
created_date: '2026-12-03T16:18:00Z'
updated_date: '2026-12-03T16:25:00Z'
labels:
  - refactor
  - architecture
dependencies:
  - GEO-036
references:
  - experiment/src/experiment/services
  - experiment/tests/services
  - pyproject.toml
  - docs/study/application-composition.md
ordinal: 41000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Reduce crowding within the experiment package without removing the src layout or replacing its existing architectural layers. Inventory actual dependencies and supported entry points, then group cohesive service implementation modules by responsibility. Preserve established CLI and Tasknest behavior, research semantics and port boundaries; avoid single-file packages or mechanical reshuffling. Organize matching tests as appropriate.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory supported imports and entry points and choose cohesive service groups based on actual dependencies; document package and compatibility decisions.
- [x] #2 Group related service implementation and tests into responsibility-based directories while retaining the established architecture layers and keeping cross-cutting BDD scenarios understandable.
- [x] #3 Preserve public CLI, Tasknest, packaged entry points, observable behavior, research evidence semantics and all existing tests and scenarios; migrate internal imports and document any changed internal paths.
- [x] #4 Update architecture contracts and mutation tests so relocated port-driven workflows remain protected from adapter and CLI imports; avoid new dependency cycles.
- [x] #5 Run focused unit, property, BDD, architecture and packaging checks and the full repository quality gate with no loss of coverage.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Inventoried CLI, Tasknest and service dependency paths. Kept src layout, architecture layers, and composition modules runs, archive and workflow; grouped run/trial specifications and port workflows, archive workflow and notices, and hosted pilot/summary helpers into run_support, archive_support and workflow_support. Moved matching property tests and documented that implementation paths changed while supported CLI and composition entry points remain. Updated imports, import-linter paths, mutation checks and BDD mapping; retained 94 collected service tests. Focused unit, property, BDD and architecture tests and prose pass. Built wheel with build/hatchling, verified all 10 moved package modules and checked both module and installed command help away from source; wheel test used available Pixi runtime packages and emitted a PROJ data warning. Full gate: 631 passed, 94.41% coverage.
<!-- SECTION:NOTES:END -->
