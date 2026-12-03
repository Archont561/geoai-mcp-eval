"""Environment and infrastructure command group."""

from experiment.cli.env._app import app
from experiment.cli.env._backend_codes import (
    EXIT_AUTH_CLIENT,
    EXIT_COMPLETION_REJECTED,
    EXIT_MODEL_ABSENT,
    EXIT_READY,
    EXIT_SSH_UNREACHABLE,
    EXIT_TOKEN_LIMIT,
    EXIT_TUNNEL_DEAD,
    backend_check_exit_code,
)
from experiment.cli.env._options import (
    ARTIFACTS_DIR_OPTION,
    BACKEND_OPT,
    CONFIG_OPT,
    CONTROL_PATH_OPT,
    EXPECTED_DIGEST_OPT,
    HOST_OPT,
    JSON_OPTION,
    MODEL_OPT,
    OPT_MODEL_OPT,
    POLL_TIMEOUT_OPT,
    RUN_ID_OPT,
    SCRIPT_ARG,
    SSH_HOST_OPT,
    TIMEOUT_OPTION,
)
from experiment.cli.env.backend_check import backend_check
from experiment.cli.env.mcp_ops import mcp_ops
from experiment.cli.env.mcp_selftest import mcp_selftest
from experiment.cli.env.model import model
from experiment.cli.env.preflight import preflight
from experiment.cli.env.qgis import app as _qgis_app  # noqa: F401
from experiment.cli.env.qgis import qgis_check, qgis_run
from experiment.cli.env.show_config import show_config

__all__ = [
    "app",
    "RUN_ID_OPT",
    "MODEL_OPT",
    "BACKEND_OPT",
    "SSH_HOST_OPT",
    "CONTROL_PATH_OPT",
    "EXPECTED_DIGEST_OPT",
    "OPT_MODEL_OPT",
    "HOST_OPT",
    "POLL_TIMEOUT_OPT",
    "CONFIG_OPT",
    "JSON_OPTION",
    "SCRIPT_ARG",
    "ARTIFACTS_DIR_OPTION",
    "TIMEOUT_OPTION",
    "EXIT_READY",
    "EXIT_SSH_UNREACHABLE",
    "EXIT_TUNNEL_DEAD",
    "EXIT_MODEL_ABSENT",
    "EXIT_AUTH_CLIENT",
    "EXIT_TOKEN_LIMIT",
    "EXIT_COMPLETION_REJECTED",
    "backend_check_exit_code",
    "preflight",
    "model",
    "backend_check",
    "show_config",
    "mcp_ops",
    "mcp_selftest",
    "qgis_check",
    "qgis_run",
]
