"""Candidate artifact validation must reject incomplete or mismatched packages."""

from __future__ import annotations

import io
import tarfile
import tempfile
import zipfile
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.build_artifacts import verify_artifacts


def _candidate(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "source"
    (root / "experiment").mkdir(parents=True)
    (root / "experiment-qgis-plugin").mkdir()
    (root / "experiment/pyproject.toml").write_text('[project]\nversion = "1.0"\n')
    (root / "experiment-qgis-plugin/pyproject.toml").write_text('[project]\nversion = "2.0"\n')
    output = tmp_path / "artifacts"
    (output / "python").mkdir(parents=True)
    (output / "plugin").mkdir()
    with zipfile.ZipFile(output / "python/experiment-1.0-py3-none-any.whl", "w") as wheel_zip:
        wheel_zip.writestr("experiment-1.0.dist-info/METADATA", "Name: experiment\nVersion: 1.0\n")
        wheel_zip.writestr("experiment/cli/__init__.py", "")
        wheel_zip.writestr("experiment/gis_ops.py", "")
    with tarfile.open(output / "python/experiment-1.0.tar.gz", "w:gz") as source_tar:
        name = "experiment-1.0/src/experiment/cli/__init__.py"
        info = tarfile.TarInfo(name)
        source_tar.addfile(info, io.BytesIO(b""))
    with zipfile.ZipFile(output / "plugin/plugin.zip", "w") as plugin_zip:
        plugin_zip.writestr("experiment_plugin/__init__.py", "def classFactory(iface): pass")
        plugin_zip.writestr("experiment_plugin/plugin.py", "")
        plugin_zip.writestr("experiment_plugin/metadata.txt", "version=2.0\n")
        plugin_zip.writestr("experiment_plugin/_vendor/qgis_sdk/__init__.py", "")
        for name in (
            "_io.py",
            "runtime/__init__.py",
            "runtime/session_lifecycle.py",
            "runtime/session_resources.py",
            "observation/__init__.py",
            "observation/host_observation.py",
            "observation/metrics.py",
            "ui/__init__.py",
            "ui/panel.py",
            "review/__main__.py",
            "session/_session.py",
            "review/_review.py",
            "session/__init__.py",
            "session/_session_io.py",
            "session/_session_ports.py",
            "session/_state.py",
            "session/_tasks.py",
            "session/_versions.py",
            "review/__init__.py",
            "review/_processing_log.py",
            "review/_review_cli.py",
            "review/_review_merge.py",
        ):
            plugin_zip.writestr(f"experiment_plugin/{name}", "")
    return root, output


@given(major=st.integers(min_value=3, max_value=999))
def test_candidates_reject_missing_and_mismatched_artifacts(major: int) -> None:
    with tempfile.TemporaryDirectory() as directory:
        root, output = _candidate(Path(directory))
        assert len(verify_artifacts(root, output)) == 3
        plugin_manifest = root / "experiment-qgis-plugin/pyproject.toml"
        plugin_manifest.write_text(f'[project]\nversion = "{major}.0"\n')
        with pytest.raises(ValueError, match="Plugin version"):
            verify_artifacts(root, output)
        plugin_manifest.write_text('[project]\nversion = "2.0"\n')
        wheel = output / "python/experiment-1.0-py3-none-any.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr(
                "experiment-1.0.dist-info/METADATA", "Name: experiment\nVersion: 1.0\n"
            )
        with pytest.raises(ValueError, match="missing application modules"):
            verify_artifacts(root, output)
        (output / "plugin/plugin.zip").unlink()
        with pytest.raises(ValueError, match="plugin ZIP"):
            verify_artifacts(root, output)
