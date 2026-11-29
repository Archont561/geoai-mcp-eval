# Experiment feature specifications

These executable specifications describe the study from the researcher's
perspective. The bindings in `experiment/tests/` use pytest-bdd to exercise the
study tool and analysis code.

| Feature | Coverage |
| --- | --- |
| `command-line.feature` | Command discovery and safe handling of invalid commands |
| `pilot-suite.feature` | Task discovery, result formats, machine-readable reports, validation, and repeated oracle checks |
| `oracle-grading.feature` | Determinism checks and unreliable grading verdicts |
| `prototype-runs.feature` | Prototype runs, scoring, token budgets, and caching |
| `experiment-runs.feature` | Model preparation, tool sessions, and experiment trials with response reuse |
| `qgis-sandbox.feature` | GIS runtime availability, version reports, and isolated script execution |
| `workflow.feature` | Research workflow from task validation to archive |
| `run-archives.feature` | Archive packing, inspection, integrity, and missing trial evidence |
| `backend-preflight.feature` | Model service configuration, readiness, connection failures, and retry policy |
| `analysis-dataset.feature` | Analysis tables, local archives, and safe remote retrieval |

Follow the [BDD scenario skill](../../.agents/skills/bdd-scenarios/SKILL.md)
when adding a feature. Describe observable domain outcomes rather than code or
command flags. Group acceptance criteria under rules, keep scenarios independent
and focused, and bind every scenario to executable steps. The architecture gate
checks that pytest collects each scenario, that every pure domain module has
at least one mirrored Hypothesis property test, and that every test in the pure
domain test suite is a Hypothesis property. It also requires every other test in
the experiment and plugin suites to be either a bound BDD scenario or a
Hypothesis property, apart from smoke tests and architecture/quality gates.

Each scenario should contain three to seven steps of its own; shared background
setup is excluded from that count. The gate checks this and requires a rule
for each scenario. For adapter, CLI, service, and plugin modules, it also checks
a mirrored property module or an explicit feature mapping. The property check
rejects tests whose only generated inputs are fixed values, but automated checks
can't establish that a property is meaningful or that a feature preserves every
previous behavioral assertion; reviewers must check both.

## Step-definition layout

Keep scenario-module step definitions in feature and scenario order, following
the steps from top to bottom rather than grouping all Given, When, and Then
bindings separately. Label groups with their feature and first scenario. A step
used by multiple scenarios is defined once, at its first use; common steps may
also live in shared fixture or step modules. Keep helper functions and fixtures
separate from scenario step groups. When a scenario changes, update the nearby
bindings without duplicating shared definitions.

## Optional live integration smoke test

This is separate from the ordinary, simulated BDD suite. On a machine with the
locked Pixi environment, QGIS, and a running local Ollama service containing
`qwen2.5:3b`, run the commands below. The model must already be installed;
check its digest before starting and retain that identity with the evidence.
Use an external output directory and do not commit the resulting artifacts.
This small pre-freeze trial is exploratory, **not a study result**.

```bash
pixi run ollama list
# Confirm qwen2.5:3b and its digest in the model list before continuing.
SMOKE_DIR="$(mktemp -d)"
pixi run experiment run codegen --driver ollama --model qwen2.5:3b \
  --task analysis-de9im-001 --repetitions 1 --no-cache --output-dir "$SMOKE_DIR/run"
test -s "$SMOKE_DIR/run/cell-B-analysis-de9im-001-r1/transcript.jsonl"
test -s "$SMOKE_DIR/run/cell-B-analysis-de9im-001-r1/score.json"
pixi run experiment archive pack --no-harvest --harvest-dir "$SMOKE_DIR/run" \
  --output "$SMOKE_DIR/run.zip" --run-id live-smoke
pixi run experiment archive inspect "$SMOKE_DIR/run.zip"
printf 'Exploratory evidence: %s\n' "$SMOKE_DIR"
```

Inspect the transcript and score rather than assuming that executing the trial
means the oracle passed. If any command fails, preserve the output and report
the infrastructure or trial failure; do not label it a successful smoke test.
The `smoke` workflow stage itself is a simulated plumbing probe, not a model run.
