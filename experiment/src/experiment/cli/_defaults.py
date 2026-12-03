"""Import-time CLI defaults, retained for stable Typer help and option behavior."""

from experiment.services.config import get_config
from experiment.services.runs import TASK_ROOT
from experiment.services.tasks import default_task_root

# Typer captures defaults when command modules are imported. Keep that lifetime
# rather than silently changing help text or the precedence of environment values.
CONFIG = get_config()
TASK_SUITE_ROOT = default_task_root()
RUN_TASK_ROOT = TASK_ROOT
