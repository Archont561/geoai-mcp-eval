---
id: GEO-047
title: Simplify CLI option declarations and run argument assembly
status: To Do
assignee: []
created_date: '2026-12-03T19:43:00Z'
updated_date: '2026-12-03T19:43:00Z'
labels:
  - refactor
  - cli
  - tests
dependencies:
  - GEO-046
references:
  - experiment/src/experiment/cli
  - docs/study/application-composition.md
ordinal: 47000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Remove fragile repeated option and argument assembly in the CLI without changing user-facing behavior. Evaluate shared option declarations only where definitions and semantics are actually identical, and replace the positional run-field zip with explicit, typed construction.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Replace the positional _RUN_FIELDS and tuple zip used for run option assembly with explicit typed named construction or an equally clear alternative; preserve all mcp, all and codegen values including fixed arms and enforcement.
- [ ] #2 Inventory repeated option definitions and centralize only genuinely identical declarations or factories; avoid merging options with different envvars, defaults, aliases, help text, validation or output semantics.
- [ ] #3 Keep JSON formatting and ordering specific to each command unless byte-for-byte behavior is preserved; preserve option help, environment precedence, parsing errors and all entry points.
- [ ] #4 Add property or behavioral tests for argument mapping, optional and boolean values, all run variants and shared option behavior, using fresh invocation contexts; run focused CLI and full quality checks.
<!-- AC:END -->
