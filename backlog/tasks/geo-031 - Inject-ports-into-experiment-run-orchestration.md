---
id: GEO-031
title: Inject ports into experiment run orchestration
status: Done
assignee: []
created_date: '2026-12-03T09:59:00Z'
updated_date: '2026-12-03T11:41:00Z'
labels:
  - architecture
  - experiment
  - refactor
dependencies:
  - GEO-016
  - GEO-021
references:
  - experiment/src/experiment/services/runs.py
  - experiment/src/experiment/services/runners/ports.py
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Incrementally refactor experiment run orchestration to depend on application-owned Protocols for task loading, run storage, clock, runner selection and scoring, building on existing HarnessPorts. Keep CLI, artifact and study behavior unchanged; construct concrete adapters at an outer composition boundary. Do not add an Effect library or rename layers solely for style.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Run orchestration depends on narrow injectable ports rather than concrete storage and task-repository imports; production composition provides existing adapters.
- [x] #2 Existing CLI arguments, trial ordering, failure statuses, transcripts, output layout and archive formats remain compatible.
- [x] #3 Tests exercise the workflow with fake ports, including errors and cleanup, while existing CLI and integration scenarios continue to pass.
- [x] #4 Update and test architecture contracts for the migrated boundary without weakening unrelated rules; the full quality gate passes.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Run selection, trial setup and execution, scoring, measurement, clock, transcript and summary/manifest persistence use workflow-owned operations. Existing service facades compose production adapters. Fake-port properties, scripted CLI smoke, integration scenarios and strict direct/indirect workflow import contracts pass.
<!-- SECTION:NOTES:END -->
