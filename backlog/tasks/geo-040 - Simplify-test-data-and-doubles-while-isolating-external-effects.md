---
id: GEO-040
title: Simplify test data and doubles while isolating external effects
status: Done
assignee: []
created_date: '2026-12-03T14:36:00Z'
updated_date: '2026-12-03T15:14:00Z'
labels:
  - tests
  - refactor
dependencies:
  - GEO-039
references:
  - experiment/tests/fakes.py
  - experiment/tests/services/test_run_workflow.py
  - experiment-qgis-plugin/tests/test_plugin_internals.py
  - experiment-qgis-plugin/tests/plugin_harness.py
ordinal: 40000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Review test helpers after plugin and test organization. Prefer Hypothesis strategies for generated data, plain helpers for fixed defaults, and protocol-constrained mocks for simple interactions; retain small behavioral fakes where stateful behavior is clearer. Replace the run_spec_factory pytest fixture with a plain helper or strategy as appropriate. External effects must be controllable in unit and property tests; direct imports are allowed and fixtures are not mandatory for every dependency. Explicitly marked integration tests may use real dependencies.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Inventory existing factories, mocks and fakes; consolidate only genuine duplication, retaining stateful fakes where they communicate behavior more clearly than mock side effects.
- [x] #2 Use Hypothesis strategies where varied data exercises a property and plain helpers for fixed defaults; remove unnecessary function-scoped fixture health-check suppressions, including for run_spec_factory.
- [x] #3 Use protocol-spec or autospecced mocks for suitable interaction tests, with explicit meaningful responses; account for protocol attribute limitations and preserve behavioral or integration coverage where interface specs are insufficient.
- [x] #4 Ensure each Hypothesis example gets fresh mutable collaborators; preserve cleanup, readable BDD actions, scenario-specific failure cases and evidence assertions.
- [x] #5 Document or enforce the repository policy that unit and property tests isolate external effects and shared mutable state while explicitly marked integration tests may use real dependencies; do not ban direct imports or require fixtures universally.
- [x] #6 Relevant unit, property, BDD and architecture tests and the full repository quality gate pass without reducing scenario coverage.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Reviewed shared fake fixtures and workflow/plugin tests: retained in-memory cache, workspace and lifecycle fakes for stateful behavior, as well as QGIS host doubles. Replaced run spec fixture with a plain builder and Hypothesis strategy; resource helpers now create fresh doubles per example with autospecced ObservationSubscription and explicit return values. Per-example temporary directories and monkeypatch contexts remove unnecessary fixture health-check suppressions. Documented isolation policy and registered integration marker; direct imports and local doubles remain allowed. Added deterministic malformed-JSON coverage to an existing property. Prose and full quality gate passed: 631 tests, 94.34% coverage.
<!-- SECTION:NOTES:END -->
