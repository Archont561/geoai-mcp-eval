// Exercise the exact github-script verdict without contacting GitHub or waiting in real time.
const fs = require('fs');
const assert = require('assert');
const workflow = fs.readFileSync('.github/workflows/relock.yml', 'utf8');
const publisher = fs.readFileSync('.github/workflows/publish-sandbox.yml', 'utf8');
assert.match(publisher, /\n  publish:\n(?:.*\n)*?    timeout-minutes: 90\n/,
  'publisher must not hold the shared queue indefinitely');
const verdict = workflow.split('\n  verdict:\n')[1];
assert(verdict, 'missing verdict job');
const script = verdict.split('          script: |\n')[1]
  .split('\n').map((line) => line.startsWith('            ') ? line.slice(12) : line).join('\n');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const runVerdict = new AsyncFunction('github', 'context', 'core', script);

async function exercise({ retry = false, failure = false, wrongHead = false, queue = 0 } = {}) {
  const oldStarted = '2026-01-01T00:00:00Z';
  const old = {
    id: 1,
    started_at: oldStarted,
    status: retry ? 'completed' : 'in_progress',
    conclusion: retry ? 'failure' : null,
    output: { title: retry ? 'Repaired-head validation timed out' : 'Waiting' },
    external_id: 'pixi-sandbox-relock:62',
  };
  const updates = [];
  let created = 0;
  let polls = 0;
  const github = { rest: {
    checks: {
      listForRef: async () => ({ data: { check_runs: [old] } }),
      create: async (opts) => { created++; return { data: { id: 2, ...opts } }; },
      update: async (opts) => { updates.push(opts); },
    },
    actions: {
      getWorkflow: async () => ({}),
      listWorkflowRuns: async ({ workflow_id }) => {
        if (workflow_id === 'publish-sandbox.yml') polls++;
        const pending = workflow_id === 'publish-sandbox.yml' && polls <= queue;
        const conclusion = failure && workflow_id === 'publish-sandbox.yml' ? 'failure' : 'success';
        return { data: { workflow_runs: [{ created_at: '2026-01-01T00:00:01Z',
          status: pending ? 'pending' : 'completed', conclusion }] } };
      },
    },
  } };
  const errors = [];
  const core = { setFailed: (message) => errors.push(message), warning: () => {} };
  const context = { repo: { owner: 'owner', repo: 'repo' }, sha: wrongHead ? 'wrong' : 'sha' };
  process.env.HEAD_SHA = 'sha';
  process.env.LOCK_GUARD_RESULT = 'success';
  process.env.CI_WORKFLOW = 'ci.yml';
  process.env.PUBLISHER_WORKFLOW = 'publish-sandbox.yml';
  const originalTimeout = global.setTimeout;
  global.setTimeout = (callback) => callback();
  try { await runVerdict(github, context, core); } finally { global.setTimeout = originalTimeout; }
  return { created, updates, errors, polls };
}

(async () => {
  const queued = await exercise({ queue: 361 });
  assert(queued.polls > 360, 'queued publisher must be allowed more than an hour');
  assert.equal(queued.updates.at(-1).conclusion, 'success');
  const retry = await exercise({ retry: true });
  assert.equal(retry.created, 1, 'retry creates a new check on the same head');
  assert.equal(retry.updates.at(-1).conclusion, 'success');
  const failed = await exercise({ failure: true });
  assert.equal(failed.updates.at(-1).conclusion, 'failure');
  const wrongHead = await exercise({ retry: true, wrongHead: true });
  assert.equal(wrongHead.created, 0);
  assert.equal(wrongHead.errors.length, 1);
  console.log('relock verdict harness passed');
})().catch((error) => { console.error(error); process.exitCode = 1; });
