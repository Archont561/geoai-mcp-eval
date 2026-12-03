---
id: GEO-046
title: Organize CLI commands as one command per file
status: To Do
assignee: []
created_date: '2026-12-03T19:43:00Z'
labels:
  - refactor
  - cli
  - architecture
  - tests
dependencies:
  - GEO-045
references:
  - experiment/src/experiment/cli
  - experiment/tests/test_architecture.py
  - tools/architecture.py
  - docs/study/application-composition.md
ordinal: 46000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Split the experiment CLI command groups into nested packages with one command handler per file, starting with env and env qgis and applying the convention consistently to the other groups. Use small explicit group registration modules and package re-exports rather than recursive automatic discovery; keep context initialization at the root.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Inventory commands, groups, command ordering, aliases, public imports and discovery behavior; convert env to a package with individual preflight, model, backend-check, config, mcp-ops and mcp-selftest files and a nested qgis package with separate check and run files.
- [ ] #2 Apply the one-command-per-file convention to tasks, score, archive and run groups; shared implementation helpers and a single implementation for hidden aliases are permitted, and registration of mcp and all must preserve their distinct command semantics without duplicating business logic.
- [ ] #3 Use lightweight explicit registration modules and package re-exports so the existing loader mounts only each top-level group; subcommands obtain the typed root context using get_context and do not register context initialization callbacks.
- [ ] #4 Preserve existing CLI names, nesting, order, hidden run cell alias, help, defaults, environment overrides, error messages and exit codes, JSON and Rich output, Tasknest and installed and module entry points; retain needed public imports or document any intentional internal path changes.
- [ ] #5 Update architecture checks and mutation tests for nested command packages, explicit exports and service composition boundaries; retain property and real-wiring BDD coverage for every migrated module.
- [ ] #6 Update documentation and run discovery, focused CLI, property and BDD checks, architecture and built-artifact smoke tests, plus the full quality gate with no coverage regression.
<!-- AC:END -->
