---
title: Application composition and resource boundaries
---

# Application composition and resource boundaries

This page describes the current prototype, not a frozen research protocol. The
workflows use ordinary Python protocols, exceptions, and context managers. The
interfaces express dependencies supplied by callers; they do not make Python
exceptions typed effects. The separation resembles dependency injection and
resource scoping in Effect-TS, but the project does not use an Effect library.

## Experiment application

The entry point in `experiment/src/experiment/__main__.py` builds the root Typer
app with the factory in `cli/_loader.py`. Command groups invoke service capabilities
through the root context. The service façades compose the production operations:

| Use case | Workflow and port definitions | Production composition and implementations |
|---|---|---|
| Run and trial | `services/run_support/run_workflow.py`: `RunOperations`, `CellSetupOperations`; `services/run_support/trial_workflow.py`: `TrialOperations` | `services/runs.py` connects task discovery, run storage, clock, scoring, measurement, and runner dispatch to `adapters/tasks/task_repository.py`, `adapters/storage/run_store.py`, `adapters/runtime/harness_io.py`, and `services/runners/`. |
| Score and load summaries | `services/scoring_workflow.py`: `RescoreOperations`, `SummaryReader` | `services/scoring.py` connects task and run storage, `adapters/storage/run_archive.py`, and the independent `experiment/oracle/` evaluators. |
| Pack, inspect, and render archives | `services/archive_support/archive_workflow.py`: `PackOperations`, `CollectionOperations`, `ArchiveReader` | `services/archive.py` composes storage, artifact collection, `RunArchive`, measurement, harvest, and summary services. |
| Model and tool execution | `services/runners/ports.py`: `HarnessPorts` and its component protocols | `services/runners/ollama.py` constructs the default chat, MCP, workspace, sandbox, and cache adapters. |

Paths in this table are relative to `experiment/src/experiment/` unless a full
repository path is shown. The façade modules are composition boundaries, not
pure workflows: they intentionally import concrete adapters. The migrated
workflow modules are narrower than the entire services package. Other services
and the plugin session façade still contain concrete composition or I/O; this
page does not claim that all application code is pure.

The run and trial port workflows and specification parsing live in
`services/run_support/`; archive orchestration and notices live in
`services/archive_support/`; hosted pilot execution and summary rendering live
in `services/workflow_support/`. The existing `services.runs`, `services.archive`,
and `services.workflow` composition boundaries remain in place. The moved
implementation module paths are internal and have changed; CLI commands,
Tasknest tasks, and the installed command remain the supported entry points.

### A fake-port example

`experiment/tests/services/run_support/test_run_workflow.py` exercises task selection and
ordering without starting runners or reading the task repository. Its fake
supplies `discover_tasks`, `load_task`, and `run_trial` to `execute_trials`:

```python
operations = FakeOperations()
results = execute_trials(Path("suite"), spec, operations)
assert operations.calls == [
    ("second", arm, repetition)
    for arm in ("A", "B")
    for repetition in range(1, spec.repetitions + 1)
]
```

The test defines `FakeOperations`, constructs a `RunSpec`, and selects the
second task. Related fake-port tests cover trial failure, score loading, archive
collection and writing, and session persistence failures. Existing BDD tests
exercise the public CLI and plugin actions rather than replacing them with fakes.

## QGIS human-reference plugin

`experiment-qgis-plugin/experiment_plugin/plugin.py` registers SDK actions and
composes session dependencies with `default_session_ports()`. Session recording is
implemented in `session/_session.py`; `SessionPorts`, `EventTracker`, and
`ObservationSubscription` are declared in `session/_session_ports.py`. The default
session façade delegates to the `session` task, IO, and version modules and the shared
`_io.py`. Review helpers live in the `review` package. Its core modules must not
import QGIS, Qt, or `qgis_sdk`.

The supported `experiment_plugin.session` and `experiment_plugin.review` imports
remain available, as does `python -m experiment_plugin.review`. The SDK entry
point remains `experiment_plugin.plugin:app`. Underscored helper module paths are
internal and have moved with their responsibilities. Host observation, the panel, and metrics have separate modules for their distinct responsibilities.

The `runtime/session_lifecycle.py` coordinator handles activation, retirement,
and failure recovery; `runtime/session_resources.py` owns a child SDK scope
and a session’s `HostHooks` subscription from `observation/host_observation.py`. Hooks gate callbacks while
paused and disconnect them on scope closure. Ending, abandoning, and unloading
retire the active session; setup, pause, and resume failures attempt cleanup.
An injected subscription can replace the host hooks for tests. Failed hook
connections are reported as incomplete observations, not as proof that an event
did not happen. The default session port implementations still live alongside
the lifecycle in `session/_session.py`; the contract does not prohibit that composition.

Panel actions use the SDK `UiContext.actions` dispatcher, including its input
validation and per-view scope. The SDK project change watch reports broad change
kinds rather than the distinct additions, removals, and project-read evidence
recorded here. The canvas extent watch does not cover scale changes, and neither
watch supplies processing history. Native observation hooks therefore remain
necessary to preserve the current evidence and failure reporting. Their gating
also waits for in-flight observations before terminal evidence is written.

## Errors and ownership

- Run selection, storage, oracle, and unexpected setup failures propagate. Trial
  drivers retain the existing behavior: token-cap exceptions produce an aborted
  trial; other driver exceptions produce an error trial, after which scoring runs.
  Driver tracebacks are available through debug logging. Interruptions derived
  directly from `BaseException` propagate after cleanup.
- Invalid run specifications and missing summaries have application exceptions
  mapped at the CLI boundary to the existing failure exit code. Archive harvest
  errors are deferred until archive writing and notices complete.
- Workflows do not close caller-supplied ports. Default live runners own their
  chat client and close it in `finally`, including on interruption; injected
  `HarnessPorts` stay caller-owned. The MCP context owns its worker thread,
  event loop, transport, and server process.
  Failed acquisition and interruption request cancellation, and pending callers
  receive a chained error if the worker stops. The worker join is bounded; Python
  cannot forcibly stop a thread that ignores cancellation.
- The completion cache opens a diskcache handle per operation and closes it with
  its context manager, even on errors. The sandbox owns its temporary directory
  and removes it on exit. `subprocess.run` waits for the direct child and kills
  and waits for it on timeout. These guarantees do not extend to detached descendants.
- A plugin session owns its observation subscription through its SDK scope. The
  tracker and record store follow the existing append and atomic-write ordering;
  a record is published only after the terminal event is written. Failed ending
  can resume hooks only when the event log remains unchanged.

## Enforced boundaries and compatibility

`pyproject.toml` defines the shipped import-linter contracts. The four experiment
workflow modules cannot import `experiment.adapters`, `experiment.cli`, Typer,
or Rich, including paths found indirectly by import-linter. The plugin core
contract forbids QGIS, Qt, and SDK imports in its listed modules, including
`session/_session_ports.py`. The separate façades and plugin action module are not
included in those focused workflow restrictions. Static import contracts are not
a proof that an operation has no side effects or that every module in a layer is
port-driven.

`experiment/tests/test_architecture.py` checks the real graph and mutates copies
to verify that representative forbidden imports break the configured contracts.
`pixi run tools run architecture`, `pixi run tools run check`, and
`pixi run tools run prose` provide the repository checks.

Public command names, arguments, trial order, transcript events, directory and
ZIP layouts, records, and exit behavior remain compatibility boundaries. Keep
the project's task, trial, run, arm, and human-reference terminology consistent.
Unknown consent, isolation, host observations, and oracle evidence remain
unknown rather than becoming fabricated values. Human-reference sessions are
descriptive, not an experimental arm. Prototype output is not a study result;
the protocol stays open until preregistration, and private or unpublished
research evidence must not be committed.

## Adapter and plugin package layout

Adapters are grouped by responsibility: `providers` owns backend SDKs and probes,
`storage` owns run archives and caches, `tasks` owns task loading and validation,
`runtime` owns process, host and harness I/O, and `mcp` owns transport.
Configuration, shared paths, GitHub workflow integration and Jenks remain at the
adapter root. The settings adapter inherits the pure domain configuration schema,
so it does not redefine its sections. Provider adapters share canonical tool-call
assembly but keep their SDK-specific conversion policies. These are internal module paths; the CLI and Tasknest commands are
unchanged. Adapter package markers remain lightweight to avoid eager SDK imports
and dependency cycles.

The plugin groups session, review, observation and UI code into corresponding
packages; `plugin.py` remains the QGIS composition root and `_io.py` is shared.
The session and review packages expose their established public APIs. The standalone
`python -m experiment_plugin.review` command remains supported. Internal helper
paths changed; the review and session core remains independent of QGIS imports.

## CLI composition and presentation

The public entry points remain `python -m experiment`, the installed experiment
command, and the Tasknest workflow commands. The entry point builds a root app with the loader factory, which discovers
non-private top-level command packages in sorted order. Each group uses an explicit
registration module and keeps each command handler in its own file; the nested
`env qgis` group follows the same convention. Internal command implementation
paths changed from modules to packages, while group-level exports remain available.
The current inventory is:

| Group | Commands | Capabilities |
| --- | --- | --- |
| `tasks` | `ls`, `show`, `validate` | Task discovery and validation |
| `score` | `eval`, `determinism`, `show` | Scoring and task lookup |
| `archive` | `pack`, `summary`, `inspect`, `prune-ci` | Archive and workflow summaries |
| `env` | `preflight`, `model`, `backend-check`, `config`, `mcp-ops`, `mcp-selftest`, `qgis check`, `qgis run` | Workflow, backend, configuration, MCP and QGIS |
| `run` | `mcp`, `all`, `codegen`, `trial`, `smoke` | Runs, workflow trials, tasks and optional archive packing |

The root callback installs a
new `CliContext` for each invocation; an explicitly supplied context is retained.
It contains typed capability protocols, not a global mutable service locator.
Production composition in `_context.py` binds those protocols to service modules;
constructing the context does not open network, process, or GIS resources.
Services acquire their external resources when called. The context also owns a
fresh `CliOutput` for each invocation: a standard console with highlighting
disabled, a plain console for task validation, and a 120-column console for task
tables. Callers can inject these consoles; terminal detection and stream capture
remain the console's responsibility. Commands use `typer.echo` for existing JSON
and error streams, while Rich progress uses the invocation's standard console.
Nested commands obtain the root context with `get_context`. Directly invoked command groups require an
explicit context; they never initialize one themselves. Root and group help do
not call services.

Command modules may import service data types and exceptions but invoke operations
only through their context. The root resolves validated configuration and both task
roots for each invocation, including eager root help, and stores them as typed
`CliDefaults` in `CliContext`. Supplied contexts carry their own defaults. A nested
Click default map supplies options before command parsing; caller maps override it,
and command-line options and their environment variables take precedence over both.
The literal defaults of `run trial` remain independent.
Shared option declarations cover only identical JSON, task-root, run-ID and model
options. Paradigm runs construct typed options by name; their arms and enforcement
remain explicit rather than relying on positional field order. Workflow model preparation
and workflow trials share a model default that is distinct from the generic backend
default; the GitHub workflow input remains separately specified.
Paired boolean help is rendered from the effective default map rather than Typer's
static option default. Standalone groups can use an explicitly supplied context;
without one they resolve help defaults but still cannot execute service operations.
`--config` on `env config` remains an inspection option, not a global override.
The architecture test checks individual imported symbols because module-level
import-linter rules cannot distinguish a data type from an implementation call.
It also checks representative prohibited imports, while import-linter continues
to enforce the service, adapter, and framework boundaries.

Rich terminal tables and panels live under `cli/_presentation`; command handlers
choose JSON or human output, manage errors, exits and progress, and call services.
A small presentation-registry prototype handles task lists, task details, archive
overviews and score summaries.
Decorators declare their input type and console policy without mutating global
state; `CliOutput` assembles an immutable, injectable registry. Dispatch uses
exact runtime types, rejects duplicate declarations and reports missing renderers.
Other views still call their presentation functions directly. JSON, stderr and
progress continue on their established paths rather than going through dispatch.
Archive fallback Markdown and workflow Markdown are persisted output, not Rich
presentation: archive summaries prefer cached text verbatim, while workflow
summary collection reads the harvest and the pure formatter constructs Markdown.
The workflow still appends the rendered text to the GitHub step summary and writes
`summary.md` in the same order. That ownership keeps archive and CI consumers
independent of Typer and Rich. CLI tests can construct fresh protocol-constrained
service doubles per invocation or property example; behavioural scenarios still
exercise the real wiring.

## Experiment vocabulary and commands

A **task** describes the work to attempt. A **paradigm** describes the interaction
approach, such as typed MCP or code generation. A **treatment** combines a paradigm,
enforcement level, and optional catalogue hash. A **trial** is one task and
condition at one repetition; a **run** collects trial executions and their evidence.
`TrialKey` identifies task, paradigm, enforcement level, and repetition. It does
not include the catalogue hash: distinct treatments can therefore share a key.

An **arm** is a study label, not a synonym for every executable paradigm. The
CLI currently executes A (typed MCP) and B (code generation); domain translation
also recognizes C, D, and H. The driver selects execution behavior, while the
backend profile supplies provider and model configuration.

`run automated` runs both automated arms, not every paradigm. `run check-wiring`
only lists discovered tasks and checks command wiring; it does not execute a trial.
`run trial` selects one workflow trial; its smoke stage writes a probe rather
than an agent result. `score rescore` scores existing run trials against the
oracle. `env qgis run` executes a Python script in a QGIS environment, not an
experiment trial. Scripts must use the current command names. The Tasknest
workflow task is `experiment trial`, which invokes `run trial`. Workflow settings
use `EXPERIMENT_RUN_ID` and `EXPERIMENT_MODEL`; the unprefixed alternatives and
`--use-cache` are not supported. Use `--cache` to enable response reuse.

### Compatibility and unresolved semantics

`TrialRequest` and `TrialSummary` are the service names. Earlier class imports
and command spellings are no longer available. Existing fields and archive keys such as
`cell`, `cells`, and `max_cell_tokens` are unchanged. The CLI exposes the token
limit as `--max-trial-tokens`. A future field migration needs explicit handling
for configuration, callers, and stored artifacts rather than a mechanical rename.

The `ollama` driver selects the model-driven A/B runners, while the resolved
backend profile may point to another supported provider. Its name does not fully
express that distinction, but changing the enum or dispatch would affect stored
values and callers. The workflow smoke probe writes `mock-smoke`, which the domain
normalizes to `ExecutionStatus.SMOKE`; it explicitly is not an agent run or study
result. `RunStage.SMOKE` describes a stage, not an execution outcome. Separating
these concepts requires a versioned historical-data policy, so their values remain
unchanged. Assertion tiers are retained until their intended ordering is settled.
