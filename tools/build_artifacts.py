"""Build and inspect candidate artifacts; never publish them."""

from __future__ import annotations

import hashlib
import shutil
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

from tasknest import ToolContext, tool


def _one(paths: list[Path], description: str) -> Path:
    if len(paths) != 1:
        raise ValueError(f"Expected one {description}, found {len(paths)}")
    return paths[0]


def _verify_wheel(wheel: Path, python_version: str) -> None:
    with zipfile.ZipFile(wheel) as wheel_zip:
        if wheel_zip.testzip() is not None:
            raise ValueError("Corrupt wheel")
        names = set(wheel_zip.namelist())
        metadata = _one([Path(n) for n in names if n.endswith(".dist-info/METADATA")], "metadata")
        text = wheel_zip.read(str(metadata)).decode()
        if f"\nVersion: {python_version}\n" not in text:
            raise ValueError("Wheel version does not match project metadata")
        if "experiment/cli/__init__.py" not in names or "experiment/gis_ops.py" not in names:
            raise ValueError("Wheel is missing application modules")


def _verify_sdist(sdist: Path, python_version: str) -> None:
    with tarfile.open(sdist, "r:gz") as source_tar:
        names = source_tar.getnames()
        if not any(name.endswith("/src/experiment/cli/__init__.py") for name in names):
            raise ValueError("Source distribution is missing application modules")
        if f"experiment-{python_version}.tar.gz" != sdist.name:
            raise ValueError("Source distribution version does not match project metadata")


def _required_plugin_files() -> set[str]:
    """Modules needed by the entry point and the review CLI in the plugin ZIP."""
    return {
        "experiment_plugin/__init__.py",
        "experiment_plugin/plugin.py",
        "experiment_plugin/runtime/__init__.py",
        "experiment_plugin/runtime/session_lifecycle.py",
        "experiment_plugin/runtime/session_resources.py",
        "experiment_plugin/_io.py",
        "experiment_plugin/observation/__init__.py",
        "experiment_plugin/observation/host_observation.py",
        "experiment_plugin/observation/metrics.py",
        "experiment_plugin/ui/__init__.py",
        "experiment_plugin/ui/panel.py",
        "experiment_plugin/review/__main__.py",
        "experiment_plugin/session/_session.py",
        "experiment_plugin/review/_review.py",
        "experiment_plugin/session/__init__.py",
        "experiment_plugin/session/_session_io.py",
        "experiment_plugin/session/_session_ports.py",
        "experiment_plugin/session/_state.py",
        "experiment_plugin/session/_tasks.py",
        "experiment_plugin/session/_versions.py",
        "experiment_plugin/review/__init__.py",
        "experiment_plugin/review/_processing_log.py",
        "experiment_plugin/review/_review_cli.py",
        "experiment_plugin/review/_review_merge.py",
        "experiment_plugin/metadata.txt",
        "experiment_plugin/_vendor/qgis_sdk/__init__.py",
    }


def _verify_plugin(plugin: Path, plugin_version: str) -> None:
    with zipfile.ZipFile(plugin) as plugin_zip:
        if plugin_zip.testzip() is not None:
            raise ValueError("Corrupt plugin ZIP")
        names = set(plugin_zip.namelist())
        required = _required_plugin_files()
        if not required.issubset(names):
            raise ValueError(
                "Plugin ZIP is missing required plugin modules, metadata, or SDK runtime"
            )
        metadata = plugin_zip.read("experiment_plugin/metadata.txt").decode().splitlines()
        if f"version={plugin_version}" not in metadata:
            raise ValueError("Plugin version does not match project metadata")
        if b"def classFactory(" not in plugin_zip.read("experiment_plugin/__init__.py"):
            raise ValueError("Plugin ZIP has no QGIS classFactory")


def verify_artifacts(root: Path, output: Path) -> list[Path]:
    """Check archive integrity, project versions, and essential packaged files."""
    python_version = tomllib.loads((root / "experiment/pyproject.toml").read_text())["project"][
        "version"
    ]
    plugin_version = tomllib.loads((root / "experiment-qgis-plugin/pyproject.toml").read_text())[
        "project"
    ]["version"]
    wheel = _one(list(output.glob("python/*.whl")), "wheel")
    sdist = _one(list(output.glob("python/*.tar.gz")), "source distribution")
    plugin = _one(list(output.glob("plugin/*.zip")), "plugin ZIP")
    _verify_wheel(wheel, python_version)
    _verify_sdist(sdist, python_version)
    _verify_plugin(plugin, plugin_version)
    return [wheel, sdist, plugin]


@tool(description="Build and validate unpublished Python and QGIS plugin artifacts.")
def build_artifacts(ctx: ToolContext) -> None:
    """Build from source with the locked release environment and record checksums."""
    root = ctx.repo_root
    output = root / "dist" / "release"
    if output.exists():
        shutil.rmtree(output)
    (output / "python").mkdir(parents=True)
    (output / "plugin").mkdir()
    ctx.run(
        [
            sys.executable,
            "-m",
            "build",
            "--no-isolation",
            "--outdir",
            str(output / "python"),
            str(root / "experiment"),
        ]
    )
    ctx.run(
        ["qgis-sdk", "build", str(root / "experiment-qgis-plugin"), "--out", str(output / "plugin")]
    )
    artifacts = verify_artifacts(root, output)
    ctx.run([sys.executable, "-m", "twine", "check", *(str(p) for p in artifacts[:2])])
    lines = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(output).as_posix()}"
        for p in artifacts
    ]
    (output / "SHA256SUMS").write_text("\n".join(lines) + "\n")
