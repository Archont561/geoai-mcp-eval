---
id: GEO-035
title: Isolate plugin observations and scope session resources
status: To Do
assignee: []
created_date: '2026-12-03T09:59:00Z'
labels:
  - architecture
  - plugin
  - reliability
dependencies:
  - GEO-034
references:
  - experiment-qgis-plugin/experiment_plugin/host_observation.py
  - experiment-qgis-plugin/experiment_plugin/plugin.py
ordinal: 35000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make host observation subscriptions and cleanup explicit at the plugin boundary, building on _SessionResources and the SDK scope rather than replacing them. Reduce global lifecycle coupling only where compatible with the existing action interface.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 An injectable observation subscription or equivalent boundary connects host events to the session and defines ownership of disconnection and scope closure.
- [ ] #2 Repeated start, stop, abandon, plugin unload and hook failures cannot leak hooks or attribute observations to the wrong session; missing evidence remains unknown.
- [ ] #3 Tests cover cleanup after partial initialization and failure, session isolation and existing SDK action behavior; Qt-free and repository quality gates remain green.
<!-- AC:END -->
