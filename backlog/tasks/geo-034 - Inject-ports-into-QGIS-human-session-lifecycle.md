---
id: GEO-034
title: Inject ports into QGIS human session lifecycle
status: To Do
assignee: []
created_date: '2026-12-03T09:59:00Z'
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
- [ ] #1 Session lifecycle logic consumes narrow injected dependencies; production SDK actions assemble existing implementations and retain current action signatures.
- [ ] #2 Session directory layout, record schema, event ordering, unknown evidence semantics and abandon behavior remain compatible.
- [ ] #3 Fake-port tests cover start, end, abandon and persistence errors; existing action-surface and session BDD tests pass without QGIS.
- [ ] #4 Plugin Qt-free core import contracts remain enforced and the full quality gate passes.
<!-- AC:END -->
