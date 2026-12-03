---
id: GEO-032
title: Separate scoring and archive workflows from concrete adapters
status: Done
assignee: []
created_date: '2026-12-03T09:59:00Z'
updated_date: '2026-12-03T11:41:00Z'
labels:
  - architecture
  - experiment
  - refactor
dependencies:
  - GEO-031
references:
  - experiment/src/experiment/services/scoring.py
  - experiment/src/experiment/services/archive.py
ordinal: 32000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Apply dependency inversion to scoring and archive use cases after the run-orchestration slice. Introduce only ports justified by the artifact-access and persistence workflows; preserve oracle independence, run-archive semantics and existing CLI interfaces.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Scoring and archive workflows consume application-owned artifact and storage interfaces, with production adapters assembled outside the workflow core.
- [x] #2 Run directories and ZIP archives retain compatible scores, manifests, validation, error behavior and public CLI output.
- [x] #3 Tests cover fake-port success and failure paths alongside existing archive and oracle integration scenarios; relevant import contracts and quality gates pass.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Archive artifact collection, packing, inspection and summary rendering, and directory/archive rescoring and summary loading use workflow-owned operations. Existing facades compose adapters. Fake-port failure/success properties and directory/ZIP CLI and oracle/archive integration scenarios pass.
<!-- SECTION:NOTES:END -->
