---
id: GEO-044
title: Scope CLI console defaults to invocation context
status: Done
assignee: []
created_date: '2026-12-03T19:43:00Z'
updated_date: '2026-12-03T19:51:00Z'
labels:
  - refactor
  - cli
  - tests
dependencies:
  - GEO-043
references:
  - experiment/src/experiment/cli/_context.py
  - experiment/src/experiment/cli/_wiring.py
  - experiment/src/experiment/cli/_presentation
  - docs/study/application-composition.md
ordinal: 44000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Remove duplicated module-level Rich console construction from CLI command groups. Give the root invocation context an injectable, typed presentation/output capability with centralized console defaults; keep service layers independent of Rich and Typer. Preserve the existing distinct console settings instead of collapsing them into a single style.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory all CLI Console constructions and their uses; centralize production construction in the root composition path and expose an injectable output capability via the existing typed context, without adding subcommand initialization callbacks or global mutable consoles.
- [x] #2 Create fresh output resources per invocation and keep caller-supplied contexts and outputs intact; support isolated test doubles or captured consoles without acquiring external resources.
- [x] #3 Preserve standard console highlight behavior, tasks validation no-color and no-markup behavior, tasks table width of 120, stdout and stderr routing, Rich progress behavior, terminal color detection, and JSON output.
- [x] #4 Migrate command groups and presentation calls; keep Rich and Typer out of services and do not combine terminal output with persisted Markdown summary generation.
- [x] #5 Add property or behavioral tests for independent repeated invocations, injected output capture, terminal and redirected output, tasks table layout, progress, JSON, and error streams; retain real-wiring scenarios.
- [x] #6 Update composition documentation and run focused CLI and architecture checks and the full quality gate with no coverage regression.
- [x] #7 Extract remaining cohesive Rich rendering such as the run banner and QGIS panels into CLI presentation modules while keeping progress, service calls, error selection and exit decisions in command handlers.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Added fresh injectable CLI output consoles to each root context while retaining the three existing display configurations and Typer JSON/error streams. Moved run banner and QGIS panels into CLI presentation modules. Focused CLI and architecture checks passed; full quality gate passed 661 tests at 94.66% coverage. Prose passed with warnings.
<!-- SECTION:NOTES:END -->
