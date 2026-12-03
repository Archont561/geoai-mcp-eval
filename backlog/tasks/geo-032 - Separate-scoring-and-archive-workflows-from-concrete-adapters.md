---
id: GEO-032
title: Separate scoring and archive workflows from concrete adapters
status: To Do
assignee: []
created_date: '2026-12-03T09:59:00Z'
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
- [ ] #1 Scoring and archive workflows consume application-owned artifact and storage interfaces, with production adapters assembled outside the workflow core.
- [ ] #2 Run directories and ZIP archives retain compatible scores, manifests, validation, error behavior and public CLI output.
- [ ] #3 Tests cover fake-port success and failure paths alongside existing archive and oracle integration scenarios; relevant import contracts and quality gates pass.
<!-- AC:END -->
