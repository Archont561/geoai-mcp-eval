"""Render and check the repository's generated README snapshots."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

READMES = {
    "templates/README.md.j2": "README.md",
    "templates/experiment-qgis-plugin-README.md.j2": "experiment-qgis-plugin/README.md",
}


def render_readmes(root: Path) -> dict[Path, str]:
    """Render the supported project-name placeholder; reject unsupported template syntax."""
    project = tomllib.loads((root / "pixi.toml").read_text())["workspace"]["name"]
    rendered = {}
    for source, output in READMES.items():
        text = (root / source).read_text().replace("{{ project_name }}", project)
        if re.search(r"{{|{%|{#", text):
            raise ValueError(f"Unsupported template expression in {source}")
        rendered[root / output] = text
    return rendered


def main() -> None:
    """Render or verify the generated README files."""
    import sys

    root = Path(__file__).resolve().parents[1]
    result = render_readmes(root)
    if sys.argv[1:] == ["--write"]:
        for path, text in result.items():
            path.write_text(text)
    elif sys.argv[1:] == ["--check"]:
        stale = []
        for path, text in result.items():
            if not path.is_file() or path.read_text() != text:
                stale.append(str(path.relative_to(root)))
        if stale:
            raise SystemExit(
                f"Stale READMEs: {', '.join(stale)}; run pixi run tools run readmes_write"
            )
    else:
        raise SystemExit("Pass --check or --write")


if __name__ == "__main__":
    main()
