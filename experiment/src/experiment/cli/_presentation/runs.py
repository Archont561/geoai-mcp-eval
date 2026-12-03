"""Rich presentation for experiment runs."""

from pathlib import Path

from rich.panel import Panel
from rich.text import Text

from experiment.services.runners.ports import RunSpec


def run_banner(spec: RunSpec, out: Path, model_label: str) -> Panel:
    return Panel(
        Text.assemble(
            ("driver=", "bold"),
            (spec.driver, "cyan"),
            ("  model=", "bold"),
            (model_label, "cyan"),
            ("  arms=", "bold"),
            (",".join(spec.arms), "cyan"),
            ("\nOutput: ", "bold"),
            (str(out), "magenta"),
            ("\nPROTOTYPE — pipeline verification only, not a study result.", "yellow"),
        ),
        title="experiment · run",
        border_style="blue",
    )
