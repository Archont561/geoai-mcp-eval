---
id: GEO-034
title: Inject ports into QGIS human session lifecycle
status: Done
assignee: []
created_date: '2026-12-03T09:59:00Z'
updated_date: '2026-12-03T13:03:00Z'
labels:
  - architecture
  - plugin
  - refactor
dependencies:
  - GEO-021
references:
  - experiment-qgis-plugin/experiment_plugin/session.py
  - experiment-qgis-plugin/experiment_plugin/plugin.py
ordinal: 34000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Refactor the plugin start, end and abandon session workflows toward explicit task catalogue, session store, clock and host-facts interfaces. Retain QGIS SDK actions as entry points, preserve Qt-free core and do not redesign the UI or change the human-reference protocol.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Session lifecycle logic consumes narrow injected dependencies; production SDK actions assemble existing implementations and retain current action signatures.
- [x] #2 Session directory layout, record schema, event ordering, unknown evidence semantics and abandon behavior remain compatible.
- [x] #3 Fake-port tests cover start, end, abandon and persistence errors; existing action-surface and session BDD tests pass without QGIS.
- [x] #4 Plugin Qt-free core import contracts remain enforced and the full quality gate passes.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Session lifecycle accepts application-owned task, clock, persistence, tracker and host-facts ports, with default dependencies assembled by the SDK entry point. Existing formats and action signatures are retained; fake-port success and persistence failure properties, existing BDD scenarios and the Qt-free import contract pass.
<!-- SECTION:NOTES:END -->
