# Contributing

Thank you for helping with the GeoAI experiment. The project is a research
prototype: the pilot suite and protocol aren't frozen, and scripted runs are
pipeline checks, not study results. Read [the project overview](README.md) and
[the contributor conventions](AGENTS.md) before starting.

## Propose a change

- For a bug or feature, use the [GitHub issue templates](https://github.com/Archont561/geoai-mcp-eval/issues/new/choose)
  and describe the problem, reproduction steps or proposed outcome.
- For local project planning, use the Backlog CLI rather than editing its
  managed files by hand:

  ```bash
  bun install --frozen-lockfile
  bun x backlog task create
  bun x backlog board
  ```

  Follow the interactive prompts to create a `GEO` work item; this is separate
  from adding a benchmark task to the experiment suite below.
- Keep changes focused, use a Conventional Commit title such as `feat: ...` or
  `fix: ...`, and complete the pull request checklist. Explain the change,
  relevant issue and validation performed, including any checks not run.

## Set up and check your changes

Install [Pixi](https://pixi.sh/) and use the committed lockfile. Pixi owns the
Python environments; use Tasknest through the `tools` task for repository
checks. Bun is used only for the pinned Backlog and agent-skill CLIs.
The Pixi `tools` task supplies the experiment source path for Tasknest's
manifest commands. If you run Tasknest directly instead, install the experiment
package or set `PYTHONPATH` to the absolute `experiment/src` path.

```bash
pixi install --locked
pixi run tools ls
pixi run tools check
pixi run tools run prose
```

The offline gate runs repository policies, formatting and lint, architecture
contracts, tests with coverage, Markdown, and generated README checks. CI also
runs workflow lint and other checks. For README changes, edit the corresponding
file under `templates/` first, then run:

```bash
pixi run tools run readmes_write
pixi run tools run readmes_check
```

Behavioral changes belong in the relevant `experiment/features/` or
`experiment-qgis-plugin/features/` specifications and their scenario steps;
use property-based tests for suitable pure edge cases. See [test layout and
architecture conventions](AGENTS.md#test-layout).

### Test isolation and doubles

Unit and property tests must isolate external effects and shared mutable state:
control network, subprocesses, host services, environment, clocks, and filesystem
access outside a test-owned temporary directory. New integration tests that use
real external dependencies should be marked `integration`, document their setup,
and avoid running against live services unless explicitly configured. QGIS SDK
host tests may also use the SDK's host markers. These guidelines aren't an
automated guarantee that every existing test is isolated.

Import code and types directly when useful; fixture injection isn't mandatory.
Use fixtures for shared setup and cleanup, local doubles for one-off cases, and
Hypothesis strategies when input variation exercises a property. Create fresh
mutable collaborators for each Hypothesis example. Use protocol-spec mocks for
simple interaction checks, with explicit responses; retain small stateful fakes
when they better express behavior. A mock spec checks interface shape, not real
behavior, and protocol attributes declared only as annotations may need special
handling. Keep contract and integration coverage for important boundaries.

## Add a benchmark task

Benchmark tasks are YAML files directly under `experiment/tasks/`. There is
**no CLI command that creates one**: copy an existing task as a starting point,
then edit it to match the schema. For example:

```bash
cp experiment/tasks/analysis-de9im-001.yaml experiment/tasks/analysis-example-002.yaml
# Edit the new YAML and provide its fixture and oracle expectations.
pixi run experiment tasks ls
pixi run experiment tasks show analysis-example-002
pixi run experiment tasks validate
```

The copied file is only a starting point; it's not a valid new task until you:

1. Give it a unique `id`, title and self-contained prompt, with the expected
   output and offline input constraints. Select the correct `family` and fill
   in the difficulty rubric and budgets.
2. Add or select a compact fixture under `experiment/tasks/fixtures/`; record
   its source URL, source file and commit, license and contamination status.
   Update [the suite provenance table](experiment/tasks/README.md) and record
   hashes for new public fixtures. Don't commit private datasets.
3. Define meaningful oracle assertions using implemented types, output paths
   and expected values, and set the applicable traps. Add oracle implementation
   and tests if the new task requires behavior that's not yet supported.
4. Keep `human_baseline.status: pending` until the suite and oracle are reviewed
   and frozen, and a human reference is properly collected and reviewed.
5. Add behavioral and property tests for the task and oracle, including both
   passing and failing examples. Validate the whole suite: the validator checks
   schema, fixtures, IDs, assertion types and the required pilot family/trap
   coverage. The JSON schema is [schema-v1.json](experiment/tasks/schema-v1.json).

`tasks ls`, `show`, `validate` and the run and score commands accept `--root`
for an alternate suite. Such a suite needs its schema and fixtures, plus the
required pilot family and trap coverage; a directory containing only a new task
isn't a valid complete pilot suite.

## Run the suite and inspect results

These commands use the committed pilot tasks and don't require a live model:

```bash
pixi run experiment tasks ls
pixi run experiment tasks show analysis-de9im-001
pixi run experiment tasks validate
pixi run experiment run check-wiring
pixi run experiment run automated --driver scripted --task all --repetitions 1 --output-dir results/contributor-demo --pack-zip
pixi run experiment score show results/contributor-demo
pixi run experiment score rescore results/contributor-demo
pixi run experiment score determinism analysis-de9im-001 --artifacts-dir results/contributor-demo/cell-A-analysis-de9im-001-r1
```

The smoke command checks plumbing without running an agent. The scripted suite
runs canned plans for both approaches and scores their outputs; it's not an LLM
experiment or a human baseline. The bundled scripted plans cover only the three
existing pilot task IDs: adding a task also requires adding and testing scripted
plans before `--task all --driver scripted` can run it. Select a subset with
`--task analysis-de9im-001` or comma-separated IDs; use `run mcp` or
`run codegen` instead of `run automated` for a single approach. Run output and the
optional ZIP are written under `results/`, which is ignored by Git. Use a fresh
output directory for each run.

The determinism command evaluates already-produced artifacts three times; it
doesn't execute a trial. `score rescore` re-scores a run directory or archive.
Consult `pixi run experiment --help` and subcommand `--help` for all options.

For an authorized live run, configure a suitable model service in
[`experiment.toml`](experiment.toml), check it with
`pixi run experiment env backend-check --help`, and use the `ollama` driver.
Live runs may incur costs or send data to a configured service; follow the
study's review and freeze requirements first. The hosted
[Experiment workflow](.github/workflows/experiment.yml) is manually dispatched;
its pilot matrix currently supports exactly two repetitions per condition.
It's distinct from CI and requires the model service and credentials to be
configured.

## Pull requests and data safety

Run the checks above before opening a pull request. Describe task sources,
licenses, oracle changes, and any new dependencies; update the lockfile via the
project's relock process when Pixi dependencies change. Never commit credentials,
private data, unpublished study outputs, recordings, QGIS binaries or local
profiles. See the [human-reference guide](experiment/tasks/HUMAN-REFERENCE.md)
and [research provenance](docs/provenance.md) before collecting or sharing data.
