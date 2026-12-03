---
id: GEO-039
title: Organize QGIS plugin tests by semantic responsibility
status: To Do
assignee: []
created_date: '2026-12-03T14:36:00Z'
labels:
  - tests
  - refactor
dependencies:
  - GEO-038
references:
  - experiment-qgis-plugin/tests
  - experiment-qgis-plugin/features
  - pyproject.toml
ordinal: 39000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
After the plugin package organization, group its tests by meaningful responsibilities such as session, review, host, UI and study. Keep cross-cutting plugin and BDD scenarios at the appropriate level rather than forcing every test into a matching source directory. Preserve shared harness and fixture visibility, feature discovery and readable scenario steps.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Move cohesive test modules into semantic directories where useful; preserve all existing tests, parametrizations, feature scenarios and evidence assertions.
- [ ] #2 Preserve pytest discovery and fixture resolution, use the narrowest useful conftest scope, and avoid duplicate module names or import-mode issues.
- [ ] #3 Keep Given setup, When actions and Then assertions explicit; do not hide research semantics or host failure variants in generic fixtures.
- [ ] #4 Focused plugin unit and BDD suites and the full repository quality gate pass with no loss of coverage or behavior.
<!-- AC:END -->
