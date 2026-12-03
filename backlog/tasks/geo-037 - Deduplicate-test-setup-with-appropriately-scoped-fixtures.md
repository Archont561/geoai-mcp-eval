---
id: GEO-037
title: Deduplicate test setup with appropriately scoped fixtures
status: Done
assignee: []
created_date: '2026-12-03T14:01:00Z'
updated_date: '2026-12-03T14:09:00Z'
labels:
  - tests
  - refactor
dependencies:
  - GEO-027
  - GEO-034
  - GEO-035
references:
  - experiment-qgis-plugin/tests/test_plugin_internals.py
  - experiment-qgis-plugin/tests/test_plugin_scenarios.py
  - experiment-qgis-plugin/tests/test_review_scenarios.py
  - experiment-qgis-plugin/tests/plugin_harness.py
  - experiment/tests/services/test_run_scenarios.py
  - experiment/tests/services/test_run_workflow.py
  - experiment/tests/fakes.py
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Refactor repeated test initialization and BDD scenario setup into focused pytest fixtures and factory fixtures, following the test scan. Prioritize plugin context and session-resource mocks, existing loaded-plugin and panel fixtures, repeated active-session and host setup, and narrowly shared experiment test setup. Reuse existing fakes and harness fixtures where semantics match. Keep the action under test explicit in When steps; do not hide behavior, assertions, scenario-specific failure modes, or evidence checks in generic fixtures.

Fixture placement controls visibility: use a test module for module-local reuse and the existing directory conftest/harness exports for cross-module reuse. Pytest scope controls lifetime independently; prefer function-scoped mutable state and per-example factories for Hypothesis.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory and consolidate genuinely duplicated initialization, reusing existing fixtures such as loaded_plugin, panel, active_session and experiment runner fakes when their behavior and teardown match; leave scenario-specific setup explicit.
- [x] #2 Place fixtures in the narrowest useful module or directory conftest/harness export, use function-scoped mutable state, and provide factories that create fresh mocks and resources per Hypothesis example; preserve teardown and prevent state leakage.
- [x] #3 BDD Given/When/Then steps remain understandable: user actions stay visible in When steps, setup stays in fixtures or Given steps, and assertions, evidence checks, variant host failures and research semantics are preserved.
- [x] #4 Existing scenario coverage and public behavior remain unchanged; relevant BDD and property tests, architecture checks and the full repository quality gate pass.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Reused loaded plugin, panel and active session fixtures; introduced function-scoped host factory and narrowly local resource, run-spec and release-context fixtures. Hypothesis factories create fresh state per example; scenario actions and variant evidence remain explicit. Verified focused BDD, property and architecture tests and the full quality gate: 629 passed, 94.34% coverage.
<!-- SECTION:NOTES:END -->
