"""Publish verified workflow artifacts as a GitHub release, never to an index."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

from packaging.version import InvalidVersion, Version
from tasknest import ToolContext, tool


def validate_tag(tag: str, version: str) -> None:
    """Require a v-prefixed numeric tag matching the Python project version."""
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Release tag must be a v-prefixed version such as v0.1.0")
    try:
        if Version(tag[1:]) != Version(version):
            raise ValueError("Release tag does not match the Python package version")
    except InvalidVersion as exc:
        raise ValueError("Invalid package version") from exc


def _run(*args: str) -> str:
    return subprocess.check_output(args, text=True).strip()


def _check_source(root: Path, sha: str) -> None:
    if os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
        raise ValueError("Publishing requires an explicit manual dispatch")
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise ValueError("Publishing is restricted to main")
    if _run("git", "-C", str(root), "rev-parse", "HEAD") != sha:
        raise ValueError("Checkout does not match the built commit")
    main = _run(
        "gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/commits/main", "--jq", ".sha"
    )
    if main != sha:
        raise ValueError("main moved since this build started; dispatch a new build")


def _verify_artifacts(root: Path, output: Path) -> list[Path]:
    # Tasknest loads tool modules by file path and does not add the repository to sys.path.
    spec = importlib.util.spec_from_file_location(
        "build_artifacts", root / "tools/build_artifacts.py"
    )
    if spec is None or spec.loader is None:
        raise ValueError("Cannot load artifact verifier")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify_artifacts(root, output)


def _check_sums(output: Path, artifacts: list[Path]) -> None:
    expected = "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(output).as_posix()}\n"
        for p in artifacts
    )
    if (output / "SHA256SUMS").read_text() != expected:
        raise ValueError("Downloaded artifacts do not match the build checksums")


def _prepare_assets(output: Path, artifacts: list[Path]) -> list[Path]:
    destination = output / "release-assets"
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir()
    for artifact in artifacts:
        shutil.copy2(artifact, destination / artifact.name)
    files = [destination / artifact.name for artifact in artifacts]
    checksums = destination / "SHA256SUMS"
    checksums.write_text(
        "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files)
    )
    return [*files, checksums]


def _create_tag(ctx: ToolContext, tag: str, sha: str) -> None:
    refs = _run("git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}")
    if refs:
        tagged = _run(
            "gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/commits/{tag}", "--jq", ".sha"
        )
        if tagged != sha:
            raise ValueError("Existing release tag does not point to the built commit")
        return
    ctx.run(
        [
            "gh",
            "api",
            "--method",
            "POST",
            f"repos/{os.environ['GITHUB_REPOSITORY']}/git/refs",
            "-f",
            f"ref=refs/tags/{tag}",
            "-f",
            f"sha={sha}",
        ]
    )


def _create_draft(ctx: ToolContext, tag: str, sha: str, assets: list[Path], notes: str) -> None:
    _create_tag(ctx, tag, sha)
    ctx.run(
        [
            "gh",
            "release",
            "create",
            tag,
            *(str(p) for p in assets),
            "--target",
            sha,
            "--title",
            tag,
            "--notes",
            notes,
            "--generate-notes",
            "--verify-tag",
            "--draft",
        ]
    )
    tagged = _run(
        "gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/commits/{tag}", "--jq", ".sha"
    )
    if tagged != sha:
        raise ValueError("Draft tag does not point to the tested commit; release remains a draft")
    ctx.run(["gh", "release", "edit", tag, "--draft=false"])


@tool(description="Publish verified build artifacts to a GitHub release.")
def publish_release(ctx: ToolContext) -> None:
    """Create a draft with generated notes and assets, then publish it."""
    root = ctx.repo_root
    tag = os.environ["RELEASE_TAG"]
    sha = os.environ["GITHUB_SHA"]
    version = tomllib.loads((root / "experiment/pyproject.toml").read_text())["project"]["version"]
    plugin = tomllib.loads((root / "experiment-qgis-plugin/pyproject.toml").read_text())["project"][
        "version"
    ]
    validate_tag(tag, version)
    if Version(plugin) != Version(version):
        raise ValueError("QGIS plugin version does not match the Python package version")
    _check_source(root, sha)
    output = root / "dist/release"
    artifacts = _verify_artifacts(root, output)
    _check_sums(output, artifacts)
    assets = _prepare_assets(output, artifacts)
    notes = (
        f"Python package version: {version}. QGIS plugin version: {plugin}. "
        "The pilot suite is not frozen. The wheel smoke test uses the locked runtime; "
        "clean-install and QGIS-host testing remain outstanding."
    )
    _create_draft(ctx, tag, sha, assets, notes)
