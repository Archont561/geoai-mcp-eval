---
id: GEO-045
title: Resolve CLI configuration defaults through root invocation context
status: To Do
assignee: []
created_date: '2026-12-03T19:43:00Z'
labels:
  - refactor
  - cli
  - configuration
  - tests
dependencies:
  - GEO-044
references:
  - experiment/src/experiment/cli/_defaults.py
  - experiment/src/experiment/cli/_context.py
  - experiment/src/experiment/cli/_loader.py
  - experiment/src/experiment/cli/_wiring.py
  - docs/study/application-composition.md
ordinal: 45000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replace the CLI import-time configuration and task-root defaults in _defaults.py with typed defaults owned by the root invocation context. Make configuration selection per invocation deliberate while preserving observable command behavior and allowing supplied test contexts to control defaults. Use root-level composition only; do not add context callbacks to subcommands.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Inventory every option currently derived from _defaults.py, including distinct task roots, archive flags and stage, run settings, backend poll timeout and QGIS timeout, and distinguish command-specific literal defaults from configuration defaults.
- [ ] #2 Load and validate effective configuration and resolve roots in the root composition path once per invocation; add typed defaults to CliContext, honor caller-supplied defaults, and remove import-time configuration loading and direct _defaults imports from command modules.
- [ ] #3 Supply defaults before nested option parsing, for example through a correctly nested Click default_map if suitable; preserve explicit command-line over environment over configured default precedence, respect caller-supplied default maps, aliases, optional values and boolean flag pairs.
- [ ] #4 Preserve command discovery, help content and displayed effective defaults, valid and invalid configuration errors, installed and module entry points, and deliberate standalone group behavior; verify help paths separately because eager help may bypass the root callback.
- [ ] #5 Add fresh-context tests covering changed configuration and environment between invocations, injected defaults, precedence and nested commands including qgis and hidden run cell alias, null and boolean values, defaults in help and bad configuration.
- [ ] #6 Update documentation to explain the change from import-time to invocation-time lifetime and run focused property, BDD, architecture and packaging checks and the full quality gate with no coverage regression.
<!-- AC:END -->
