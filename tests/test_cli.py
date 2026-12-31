# SPDX-License-Identifier: Apache-2.0
"""CLI tests using Typer's CliRunner."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ezshot import __version__, cli
from ezshot.config import PinnedVersions
from ezshot.doctor import CheckResult, DoctorReport, SystemSpecs

runner = CliRunner()
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "minimal_studio.yaml"


def test_cli_version() -> None:
    result = runner.invoke(cli.app, ["version"])
    assert result.exit_code == 0
    assert f"ezshot {__version__}" in result.output
    assert "blender=5.2.x LTS" in result.output


def test_cli_catalog_and_validate() -> None:
    cat_res = runner.invoke(cli.app, ["catalog", "--json"])
    assert cat_res.exit_code == 0
    payload = json.loads(cat_res.output)
    assert payload["schema_version"] == "2.0"

    val_res = runner.invoke(cli.app, ["validate", str(FIXTURE)])
    assert val_res.exit_code == 0
    assert "VALID minimal_studio_fixture" in val_res.output


def test_cli_doctor_json_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_report = DoctorReport(
        ok=True,
        system=SystemSpecs(
            os_name="Linux",
            os_release="6.x",
            machine="x86_64",
            cpu_threads=4,
            ram_total_gb=16.0,
            ram_available_gb=10.0,
            disk_free_gb=40.0,
            disk_total_gb=100.0,
        ),
        pinned=PinnedVersions(),
        checks=[CheckResult(name="python", status="pass", summary="Python 3.12.10")],
    )
    monkeypatch.setattr(cli, "run_doctor", lambda probe_blender=False: fake_report)
    result = runner.invoke(cli.app, ["doctor", "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["ok"] is True
    assert payload["checks"][0]["name"] == "python"
