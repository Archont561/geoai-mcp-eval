"""Backend check exit codes."""

from experiment.domain.backend import BackendCheckExitCode

EXIT_READY: BackendCheckExitCode = BackendCheckExitCode.READY
EXIT_SSH_UNREACHABLE: BackendCheckExitCode = BackendCheckExitCode.SSH_UNREACHABLE
EXIT_TUNNEL_DEAD: BackendCheckExitCode = BackendCheckExitCode.TUNNEL_DEAD
EXIT_MODEL_ABSENT: BackendCheckExitCode = BackendCheckExitCode.MODEL_ABSENT
EXIT_AUTH_CLIENT: BackendCheckExitCode = BackendCheckExitCode.AUTH_CLIENT
EXIT_TOKEN_LIMIT: BackendCheckExitCode = BackendCheckExitCode.TOKEN_LIMIT
EXIT_COMPLETION_REJECTED: BackendCheckExitCode = BackendCheckExitCode.COMPLETION_REJECTED


def backend_check_exit_code(kind: str) -> int:
    """Map a semantic :class:`BackendCheckError` kind to its CLI exit status."""
    return int(BackendCheckExitCode.from_error_kind(kind))
