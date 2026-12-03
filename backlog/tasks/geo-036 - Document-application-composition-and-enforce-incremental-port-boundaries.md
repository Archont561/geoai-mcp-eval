---
id: GEO-036
title: Document application composition and enforce incremental port boundaries
status: To Do
assignee: []
created_date: '2026-12-03T09:59:00Z'
labels:
  - architecture
  - documentation
dependencies:
  - GEO-031
  - GEO-032
  - GEO-033
  - GEO-034
  - GEO-035
references:
  - pyproject.toml
  - AGENTS.md
ordinal: 36000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Document the resulting experiment and plugin composition boundaries, workflow dependencies, expected errors and resource lifetimes. Clarify conceptual Effect-TS parallels without introducing a dependency or implying Python exceptions are typed effects.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Architecture documentation maps entry points, workflows, ports, concrete adapters and resource scopes to real repository paths and gives an example of testing a workflow with fakes.
- [ ] #2 Contracts test the boundaries actually migrated and reject representative forbidden imports without blocking the composition root; no broad unsupported claims of purity are made.
- [ ] #3 Existing naming, CLI compatibility, research and evidence-preservation constraints are recorded; documentation and full quality checks pass.
<!-- AC:END -->
