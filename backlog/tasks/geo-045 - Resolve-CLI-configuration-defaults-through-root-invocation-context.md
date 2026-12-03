---
id: GEO-045
title: Resolve CLI configuration defaults through root invocation context
status: Done
assignee: []
created_date: '2026-12-03T19:43:00Z'
updated_date: '2026-12-03T21:03:00Z'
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
- [x] #1 Inventory every option currently derived from _defaults.py, including distinct task roots, archive flags and stage, run settings, backend poll timeout and QGIS timeout, and distinguish command-specific literal defaults from configuration defaults.
- [x] #2 Load and validate effective configuration and resolve roots in the root composition path once per invocation; add typed defaults to CliContext, honor caller-supplied defaults, and remove import-time configuration loading and direct _defaults imports from command modules.
- [x] #3 Supply defaults before nested option parsing, for example through a correctly nested Click default_map if suitable; preserve explicit command-line over environment over configured default precedence, respect caller-supplied default maps, aliases, optional values and boolean flag pairs.
- [x] #4 Preserve command discovery, help content and displayed effective defaults, valid and invalid configuration errors, installed and module entry points, and deliberate standalone group behavior; verify help paths separately because eager help may bypass the root callback.
- [x] #5 Add fresh-context tests covering changed configuration and environment between invocations, injected defaults, precedence and nested commands including qgis and hidden run cell alias, null and boolean values, defaults in help and bad configuration.
- [x] #6 Update documentation to explain the change from import-time to invocation-time lifetime and run focused property, BDD, architecture and packaging checks and the full quality gate with no coverage regression.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Investigation: a root Click default_map supplies configuration-backed nested option values and respects Click argument and environment precedence, but Typer renders paired boolean-flag help using the static option default rather than the effective default_map value. A direct migration rendered --cache help as no-cache while the effective default was true. Resolve and regression-test dynamic boolean help and standalone supplied contexts before removing import-time defaults. No partial runtime migration retained.

Inventory: tasks ls/show/validate and score eval/determinism use TASK_SUITE_ROOT; run mcp/all/codegen/smoke use RUN_TASK_ROOT. Run mcp/all/codegen use configured driver, backend, repetitions, max_cell_tokens and use_cache; mcp/all additionally use configured enforce. Archive pack uses configured fail_on_missing, skip_oracle and stage. Env backend-check uses configured poll_timeout_s; env qgis run uses configured timeout_s. Click parameter names differ from flags for max_cell_tokens, use_cache, poll_timeout_s and timeout_s. The hidden run cell alias and trial retain literal stage, enforce, repetitions, model and cache defaults; archive repetitions and env backend are also literal, not the similarly named configured defaults. Both task roots currently resolve through paths.tasks_root, but RUN_TASK_ROOT is a separately imported, import-time constant. A prototype passed 154 focused tests but missed score determinism and qgis timeout until the generated command tree was inspected; do not treat those tests alone as migration coverage.

Implemented invocation-scoped validated defaults and nested default-map overlay, eager root composition, per-invocation boolean help rendering, and deliberate standalone group defaults without initializing services. Focused property and BDD tests, all 12 import contracts, clean-code, full quality gate (676 passed, 94.71% coverage), prose and built-wheel smoke passed. Typer minimum set to 0.27.3 for the vendored Click API used by Typer command subclasses.
<!-- SECTION:NOTES:END -->
