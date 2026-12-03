# Experiment workflow resource ownership

Run and scoring workflows receive operations from their composition facade and do
not close caller-supplied ports. A live runner that creates its own chat client
closes it in `finally`, including on interruption. An injected `HarnessPorts`
container remains caller-owned. The runner enters its MCP session with a context
manager; the session owns its worker thread, event loop, transport and server
process. Failed or interrupted acquisition requests cancellation and joins the
worker. If the worker terminates while a call is pending, the waiting caller
receives an exception chained to the worker failure rather than blocking forever.
Shutdown uses a bounded join: Python cannot forcibly stop a thread whose
underlying operation ignores cancellation.

The completion cache opens its diskcache handle per operation and closes it via
its context manager, even on errors. The sandbox owns its temporary directory and
removes it on exit. `subprocess.run` owns the child process, waits for it and
kills and waits for it on timeout. These guarantees concern the direct child;
no guarantee is made for independently detached descendants.

Trial driver exceptions retain the historical behavior: token-cap failures are
recorded as aborted and other `Exception` failures are recorded as trial errors,
then scoring proceeds. Interruptions derived directly from `BaseException`
propagate after cleanup. Task discovery, storage, scoring and unexpected setup
failures propagate. Missing summaries and invalid run specifications have
explicit application exceptions, mapped to the existing CLI exit code 1.
Archive harvest errors are deferred until the archive and notices are written.
