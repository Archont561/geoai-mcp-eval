---
id: GEO-043
title: Refactor CLI composition and presentation boundaries
status: Done
assignee: []
created_date: '2026-12-03T18:27:00Z'
updated_date: '2026-12-03T18:56:00Z'
labels:
  - refactor
  - architecture
  - tests
dependencies:
  - GEO-042
references:
  - experiment/src/experiment/cli
  - experiment/src/experiment/services
  - experiment/tests/test_cli_scenarios.py
  - experiment/tests/fixtures.py
  - pyproject.toml
  - docs/study/application-composition.md
ordinal: 43000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Refactor the experiment CLI to separate command routing, typed service composition and presentation, while preserving observable behavior. Inventory the current commands, service imports, import-time defaults, terminal output and archived/GitHub Markdown summaries before choosing boundaries.

Define a typed root CLI context in a private context module, with narrow service protocols and typed accessors for command groups; wire concrete services separately and initialize the context in the root loader callback. Keep a caller-supplied context for tests and embedding. Avoid global mutable context, circular imports, untyped service locators and unnecessary eager external-resource acquisition.

Move substantial Rich presentation out of command handlers into cohesive CLI presentation modules; the CLI is itself an I/O adapter, so services must remain independent of Rich and Typer. Evaluate separating structured summary collection from Markdown formatting for archive and GitHub Actions summaries without changing saved artifact or CI semantics.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory CLI commands, service calls, module-import-time configuration and public entry points; document context lifetime, service and error types, dependency direction, and decisions about Markdown summary ownership.
- [x] #2 Introduce a typed root context with focused service interfaces and typed context accessors; centralize concrete service wiring and initialize it in the loader without overwriting an injected context or acquiring expensive external resources unnecessarily.
- [x] #3 Migrate all command groups to injected capabilities instead of importing concrete services directly; update architecture contracts and mutation tests to enforce the intended composition boundary without blocking service result and exception types or creating cycles.
- [x] #4 Extract cohesive Rich rendering from command handlers into CLI presentation modules; retain routing, format choice, progress, errors and exit codes at the CLI boundary, and keep services free of presentation-framework dependencies.
- [x] #5 Separate summary data collection from archive and GitHub Markdown formatting where appropriate, preserving cached and generated summaries, archive contents, output side effects and CI workflows.
- [x] #6 Provide a CliRunner fixture and fresh typed dummy context or factory with test service doubles; isolate mutable collaborators for every test and Hypothesis example, and retain BDD and integration coverage using real default wiring.
- [x] #7 Preserve installed and module CLI, Tasknest commands, command discovery, help and defaults, environment overrides, JSON and human output, stderr, exit codes and repeated or embedded invocations; handle help and standalone command contexts deliberately.
- [x] #8 Run focused property, BDD, architecture and packaging checks plus the full repository quality gate with no loss of coverage; document changed internal paths and composition decisions.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
CLI capabilities are wired per invocation, including standalone groups; import-time defaults are centralized to preserve Typer help and environment precedence. Architecture checks prohibit concrete service imports outside composition while allowing explicit DTOs and errors. Rich presentation is separated from routing, and persisted archive and workflow Markdown retain their ownership and side effects. Property and BDD coverage use isolated doubles and real wiring respectively. Packaging was validated with temporary build tooling because the locked release environment could not be restored locally.
<!-- SECTION:NOTES:END -->
