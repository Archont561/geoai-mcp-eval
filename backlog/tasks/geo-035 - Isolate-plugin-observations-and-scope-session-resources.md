---
id: GEO-035
title: Isolate plugin observations and scope session resources
status: Done
assignee: []
created_date: '2026-12-03T09:59:00Z'
updated_date: '2026-12-03T13:03:00Z'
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
- [x] #1 An injectable observation subscription or equivalent boundary connects host events to the session and defines ownership of disconnection and scope closure.
- [x] #2 Repeated start, stop, abandon, plugin unload and hook failures cannot leak hooks or attribute observations to the wrong session; missing evidence remains unknown.
- [x] #3 Tests cover cleanup after partial initialization and failure, session isolation and existing SDK action behavior; Qt-free and repository quality gates remain green.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Added an injectable session-owned observation subscription boundary. Session scopes now clean up after failed acquisition, pause, resume and partial setup; callback gating and existing isolation/unload behavior remain intact. Fake subscription/failure properties, observation BDD scenarios and full checks pass.
<!-- SECTION:NOTES:END -->
