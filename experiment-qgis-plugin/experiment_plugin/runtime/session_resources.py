"""Own session subscriptions and bind them to the SDK scope."""

from __future__ import annotations

from qgis_sdk.core import PluginContext

from experiment_plugin.observation import host_observation
from experiment_plugin.session import _session as baseline
from experiment_plugin.session import _state
from experiment_plugin.session._session_ports import ObservationSubscription


class SessionResources:
    """Tie one session's host hooks to the plugin's SDK lifetime."""

    def __init__(
        self,
        session: baseline.HumanBaselineSession,
        ctx: PluginContext | None,
        hooks: ObservationSubscription | None = None,
    ) -> None:
        self.session = session
        self.hooks = hooks if hooks is not None else host_observation.HostHooks()
        self.scope = None
        try:
            self.scope = ctx.scope.child() if ctx is not None else None
            if self.scope is not None:
                self.scope.on_close(self._on_scope_close)
        except BaseException as error:
            try:
                try:
                    self.close()
                finally:
                    self.hooks.close()
            except BaseException as cleanup_error:
                raise BaseExceptionGroup(
                    "resource setup and cleanup failed", [error, cleanup_error]
                ) from None
            raise

    def close(self) -> None:
        if self.scope is not None:
            self.scope.close()
        else:
            self._on_scope_close()

    def _abandon_if_active(self) -> BaseException | None:
        active = _state.ACTIVE[_state.SESSION_KEY] is self.session
        failure: BaseException | None = None
        try:
            if active:
                baseline.abandon_session(self.session, reason="plugin unloaded")
        except BaseException as exc:
            self.session.status = "incomplete"
            failure = exc
        finally:
            if active:
                _state.LAST[_state.SESSION_KEY] = self.session
                _state.ACTIVE[_state.SESSION_KEY] = None
            if _state.RUNTIME[_state.RESOURCES_KEY] is self:
                _state.RUNTIME[_state.RESOURCES_KEY] = None
        return failure

    def _on_scope_close(self) -> None:
        failures: list[BaseException] = []
        try:
            self.hooks.pause()
        except BaseException as error:
            failures.append(error)
        failure = self._abandon_if_active()
        if failure is not None:
            failures.append(failure)
        try:
            self.hooks.close()
        except BaseException as error:
            failures.append(error)
        if len(failures) == 1:
            raise failures[0]
        if failures:
            raise BaseExceptionGroup("session cleanup failed", failures) from None
