# SPDX-License-Identifier: Apache-2.0
"""Unit tests for ezshot.doctor (mocked so CI passes without Blender or FFmpeg)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ezshot import doctor
from ezshot.config import PinnedVersions


def test_parse_blender_version() -> None:
    assert doctor.parse_blender_version("Blender 5.2.3\n\tbuild date: 2026-10-22") == (
        "5.2.3",
        "5.2",
    )
    assert doctor.parse_blender_version("Blender 4.5.10") == ("4.5.10", "4.5")
    assert doctor.parse_blender_version("not blender") is None


def test_parse_ffmpeg_info() -> None:
    sample = (
        "ffmpeg version 9.1-full_build-www.gyan.dev Copyright (c) 2000-2026\n"
        "configuration: --enable-gpl --enable-version3 --enable-libx264"
    )
    version, license_hint = doctor.parse_ffmpeg_info(sample)
    assert version == "9.1-full_build-www.gyan.dev"
    assert license_hint == "GPL-3.0"


def test_check_blender_accepts_exact_lts_series(monkeypatch: pytest.MonkeyPatch) -> None:
    pinned = PinnedVersions(blender_lts_series="5.2", blender_tested_version="5.2.3")
    monkeypatch.setattr(doctor, "find_blender_executable", lambda _s: Path("/fake/blender"))
    monkeypatch.setattr(
        doctor,
        "_run_text_command",
        lambda _args, timeout=30: (0, "Blender 5.2.3\n"),
    )
    result, exe = doctor.check_blender(pinned)
    assert result.status == "pass"
    assert exe == Path("/fake/blender")
    assert "5.2.3" in result.summary


@pytest.mark.parametrize("reported", ["Blender 4.5.10", "Blender 5.3.1"])
def test_check_blender_rejects_wrong_series(monkeypatch: pytest.MonkeyPatch, reported: str) -> None:
    pinned = PinnedVersions(blender_lts_series="5.2", blender_tested_version="5.2.3")
    monkeypatch.setattr(doctor, "find_blender_executable", lambda _s: Path("/fake/blender"))
    monkeypatch.setattr(doctor, "_run_text_command", lambda _args, timeout=30: (0, reported))
    result, _ = doctor.check_blender(pinned)
    assert result.status == "fail"
    assert "expected 5.2.x LTS" in result.summary


def test_check_ffmpeg_missing_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "find_ffmpeg_executable", lambda _name: None)
    result = doctor.check_ffmpeg_tool("ffmpeg")
    assert result.status == "fail"
    assert "not found" in result.summary


def test_check_disk_space_enforces_floor() -> None:
    pinned = PinnedVersions(min_free_disk_gb=5.0)
    low = doctor.SystemSpecs(
        os_name="Windows", os_release="11", machine="AMD64", cpu_threads=4, disk_free_gb=2.4
    )
    assert doctor.check_disk_space(low, pinned).status == "fail"

    ok = low.model_copy(update={"disk_free_gb": 50.0})
    assert doctor.check_disk_space(ok, pinned).status == "pass"


def test_probe_blender_worker_parses_json(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    worker = tmp_path / "worker.py"
    worker.write_text("# stub", encoding="utf-8")
    monkeypatch.setattr(doctor, "find_blender_worker_script", lambda _r: worker)

    def _fake_run(args: list[str], timeout: int = 90) -> tuple[int, str]:
        out_index = args.index("--out") + 1
        Path(args[out_index]).write_text(
            """
            {
              "worker_name": "ezshot-blender-worker",
              "worker_license": "GPL-3.0-or-later",
              "blender_version": "5.2.3",
              "blender_version_tuple": [5, 2, 3],
              "cycles_available": true,
              "compute_devices": [{"name": "CPU", "device_type": "CPU", "use": true}]
            }
            """,
            encoding="utf-8",
        )
        return 0, ""

    monkeypatch.setattr(doctor, "_run_text_command", _fake_run)
    check, probe = doctor.probe_blender_worker(Path("/fake/blender"), tmp_path)
    assert check.status == "pass"
    assert probe is not None
    assert probe.blender_version == "5.2.3"
    assert probe.worker_license == "GPL-3.0-or-later"
