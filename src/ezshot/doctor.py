# SPDX-License-Identifier: Apache-2.0
"""Environment diagnostics and subprocess probe for EzShot."""

from __future__ import annotations

import ctypes
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from ezshot.config import PinnedVersions, load_pinned_versions
from ezshot.paths import (
    find_blender_executable,
    find_blender_worker_script,
    find_ffmpeg_executable,
    find_repo_root,
    find_tool_on_path,
)
from ezshot.worker_protocol import ProbeResult, read_json_model

CheckStatus = Literal["pass", "warn", "fail"]

BLENDER_VERSION_RE = re.compile(r"Blender\s+(\d+)\.(\d+)(?:\.(\d+))?")
FFMPEG_VERSION_RE = re.compile(r"(?:ffmpeg|ffprobe)\s+version\s+([^\s]+)")
FFMPEG_CONFIG_RE = re.compile(r"configuration:\s*(.+)")


class CheckResult(BaseModel):
    """Single environment check entry."""

    name: str
    status: CheckStatus
    summary: str
    detail: str | None = None
    remediation: str | None = None


class SystemSpecs(BaseModel):
    """Snapshot of the local machine hardware and operating system."""

    os_name: str
    os_release: str
    machine: str
    cpu_threads: int
    ram_total_gb: float | None = None
    ram_available_gb: float | None = None
    disk_free_gb: float | None = None
    disk_total_gb: float | None = None


class DoctorReport(BaseModel):
    """Full output of `ezshot doctor`."""

    ok: bool
    system: SystemSpecs
    pinned: PinnedVersions
    checks: list[CheckResult] = Field(default_factory=list)
    blender_probe: ProbeResult | None = None


def _read_ram_gb() -> tuple[float | None, float | None]:
    """Read total and available RAM cross-platform without WMI/CIM."""
    try:
        if sys.platform == "win32":

            class _MemoryStatusEx(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = _MemoryStatusEx()
            stat.dwLength = ctypes.sizeof(_MemoryStatusEx)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                gib = 1024**3
                return round(stat.ullTotalPhys / gib, 1), round(stat.ullAvailPhys / gib, 1)
            return None, None

        if sys.platform == "linux":
            meminfo: dict[str, int] = {}
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                parts = line.split(":")
                if len(parts) == 2:
                    key = parts[0].strip()
                    val = parts[1].strip().split()[0]
                    if val.isdigit():
                        meminfo[key] = int(val)
            total = meminfo.get("MemTotal")
            avail = meminfo.get("MemAvailable")
            return (
                round(total / (1024**2), 1) if total else None,
                round(avail / (1024**2), 1) if avail else None,
            )
    except OSError:
        return None, None
    return None, None


def collect_system_specs(target_path: Path) -> SystemSpecs:
    """Collect OS, CPU threads, RAM, and disk usage for target_path."""
    ram_total, ram_avail = _read_ram_gb()
    disk_free = None
    disk_total = None
    try:
        usage = shutil.disk_usage(target_path)
        gib = 1024**3
        disk_free = round(usage.free / gib, 1)
        disk_total = round(usage.total / gib, 1)
    except OSError:
        pass
    return SystemSpecs(
        os_name=platform.system(),
        os_release=platform.release(),
        machine=platform.machine(),
        cpu_threads=os.cpu_count() or 1,
        ram_total_gb=ram_total,
        ram_available_gb=ram_avail,
        disk_free_gb=disk_free,
        disk_total_gb=disk_total,
    )


def _run_text_command(args: list[str], timeout: int = 30) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, str(exc)
    combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part).strip()
    return proc.returncode, combined


def parse_blender_version(output: str) -> tuple[str, str] | None:
    """Parse (full_version, major_minor) from `blender --version` output."""
    match = BLENDER_VERSION_RE.search(output)
    if not match:
        return None
    major, minor, patch = match.group(1), match.group(2), match.group(3)
    full = f"{major}.{minor}.{patch}" if patch is not None else f"{major}.{minor}"
    return full, f"{major}.{minor}"


def parse_ffmpeg_info(output: str) -> tuple[str | None, str]:
    """Parse (version, license_hint) from `ffmpeg -version` or `ffprobe -version` output."""
    ver_match = FFMPEG_VERSION_RE.search(output)
    version = ver_match.group(1) if ver_match else None
    config_match = FFMPEG_CONFIG_RE.search(output)
    if config_match and "--enable-gpl" in config_match.group(1):
        license_hint = (
            "GPL-3.0" if "--enable-version3" in config_match.group(1) else "GPL-2.0-or-later"
        )
    elif config_match:
        license_hint = (
            "LGPL-3.0-or-later"
            if "--enable-version3" in config_match.group(1)
            else "LGPL-2.1-or-later"
        )
    else:
        license_hint = "unknown"
    return version, license_hint


def check_python(pinned: PinnedVersions) -> CheckResult:
    """Verify the running Python version meets python_min."""
    req_parts = tuple(int(p) for p in pinned.python_min.split(".")[:2])
    cur = (sys.version_info.major, sys.version_info.minor)
    cur_str = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if cur >= req_parts:
        return CheckResult(name="python", status="pass", summary=f"Python {cur_str}")
    return CheckResult(
        name="python",
        status="fail",
        summary=f"Python {cur_str} is older than required {pinned.python_min}",
        remediation=f"Install Python {pinned.python_min}+ and recreate .venv with `uv sync`.",
    )


def check_cli_tool(tool_name: str, required: bool = True) -> CheckResult:
    """Verify a standard CLI tool (uv or git) is installed and callable."""
    path = find_tool_on_path(tool_name)
    if not path:
        return CheckResult(
            name=tool_name,
            status="fail" if required else "warn",
            summary=f"{tool_name} not found on PATH",
            remediation=f"Install {tool_name} and ensure it is available on PATH.",
        )
    code, output = _run_text_command([str(path), "--version"], timeout=15)
    first_line = output.splitlines()[0].strip() if output else str(path)
    if code != 0:
        return CheckResult(
            name=tool_name,
            status="fail" if required else "warn",
            summary=f"{tool_name} failed to run",
            detail=first_line,
            remediation=f"Reinstall {tool_name} and verify `{tool_name} --version` works.",
        )
    return CheckResult(name=tool_name, status="pass", summary=first_line, detail=str(path))


def check_blender(pinned: PinnedVersions) -> tuple[CheckResult, Path | None]:
    """Verify Blender is installed and strictly matches the pinned LTS series."""
    blender_bin = find_blender_executable(pinned.blender_lts_series)
    if not blender_bin:
        return (
            CheckResult(
                name="blender",
                status="fail",
                summary=f"Blender {pinned.blender_lts_series}.x LTS not found",
                remediation=(
                    "Install with: "
                    f"`winget install --id BlenderFoundation.Blender --exact "
                    f"--version {pinned.blender_tested_version}`"
                ),
            ),
            None,
        )

    code, output = _run_text_command([str(blender_bin), "--version"], timeout=30)
    if code != 0:
        return (
            CheckResult(
                name="blender",
                status="fail",
                summary="Blender executable failed to report version",
                detail=output[:240],
                remediation="Reinstall Blender 5.2 LTS and verify it launches cleanly.",
            ),
            blender_bin,
        )

    parsed = parse_blender_version(output)
    if not parsed:
        return (
            CheckResult(
                name="blender",
                status="fail",
                summary="Could not parse Blender version output",
                detail=output[:240],
            ),
            blender_bin,
        )

    full_version, series = parsed
    if series != pinned.blender_lts_series:
        return (
            CheckResult(
                name="blender",
                status="fail",
                summary=(
                    f"Found Blender {full_version}, expected {pinned.blender_lts_series}.x LTS"
                ),
                detail=str(blender_bin),
                remediation=(
                    f"Install Blender {pinned.blender_tested_version} LTS or set "
                    "EZSHOT_BLENDER_BIN to the 5.2 executable."
                ),
            ),
            blender_bin,
        )

    return (
        CheckResult(
            name="blender",
            status="pass",
            summary=f"Blender {full_version} LTS",
            detail=str(blender_bin),
        ),
        blender_bin,
    )


def check_ffmpeg_tool(tool_name: str) -> CheckResult:
    """Verify ffmpeg or ffprobe is installed and runnable."""
    exe = find_ffmpeg_executable(tool_name)
    if not exe:
        return CheckResult(
            name=tool_name,
            status="fail",
            summary=f"{tool_name} not found",
            remediation="Install with: `winget install --id Gyan.FFmpeg --exact`",
        )
    code, output = _run_text_command([str(exe), "-version"], timeout=15)
    if code != 0:
        return CheckResult(
            name=tool_name,
            status="fail",
            summary=f"{tool_name} failed to run",
            detail=output[:240],
        )
    version, license_hint = parse_ffmpeg_info(output)
    label = f"{tool_name} {version or 'unknown'} ({license_hint})"
    return CheckResult(name=tool_name, status="pass", summary=label, detail=str(exe))


def check_disk_space(system: SystemSpecs, pinned: PinnedVersions) -> CheckResult:
    """Verify free disk space is above the safety floor."""
    if system.disk_free_gb is None:
        return CheckResult(
            name="disk",
            status="warn",
            summary="Could not read free disk space",
        )
    if system.disk_free_gb < pinned.min_free_disk_gb:
        return CheckResult(
            name="disk",
            status="fail",
            summary=(
                f"Low disk space: {system.disk_free_gb:.1f} GB free "
                f"(minimum {pinned.min_free_disk_gb:.1f} GB)"
            ),
            remediation="Free disk space before running renders.",
        )
    return CheckResult(
        name="disk",
        status="pass",
        summary=f"{system.disk_free_gb:.1f} GB free (floor {pinned.min_free_disk_gb:.1f} GB)",
    )


def check_dual_licenses(repo_root: Path) -> CheckResult:
    """Verify both Apache-2.0 root license and GPL-3.0 worker license files exist."""
    root_lic = repo_root / "LICENSE"
    worker_lic = repo_root / "renderers" / "blender_worker" / "LICENSE"
    missing: list[str] = []
    if not root_lic.is_file():
        missing.append("LICENSE (Apache-2.0)")
    if not worker_lic.is_file():
        missing.append("renderers/blender_worker/LICENSE (GPL-3.0-or-later)")
    if missing:
        return CheckResult(
            name="licenses",
            status="fail",
            summary=f"Missing license files: {', '.join(missing)}",
            remediation="Restore missing LICENSE files before distributing or rendering.",
        )
    return CheckResult(
        name="licenses",
        status="pass",
        summary="Apache-2.0 root and GPL-3.0-or-later blender_worker licenses present",
    )


def probe_blender_worker(
    blender_bin: Path, repo_root: Path
) -> tuple[CheckResult, ProbeResult | None]:
    """Run the GPL-3.0-or-later worker in headless Blender and read its JSON probe."""
    worker_script = find_blender_worker_script(repo_root)
    if not worker_script.is_file():
        return (
            CheckResult(
                name="blender_probe",
                status="fail",
                summary=f"Worker script missing: {worker_script}",
            ),
            None,
        )

    with tempfile.TemporaryDirectory(prefix="ezshot_probe_") as tmp_dir:
        out_path = Path(tmp_dir) / "probe_result.json"
        cmd = [
            str(blender_bin),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(worker_script),
            "--",
            "--mode",
            "probe",
            "--out",
            str(out_path),
        ]
        code, output = _run_text_command(cmd, timeout=90)
        if code != 0 or not out_path.is_file():
            return (
                CheckResult(
                    name="blender_probe",
                    status="fail",
                    summary=f"Blender worker probe failed (exit {code})",
                    detail=output[-400:] if output else "No output from Blender worker.",
                    remediation=(
                        "Check Blender installation and renderers/blender_worker/worker.py."
                    ),
                ),
                None,
            )
        try:
            probe = read_json_model(ProbeResult, out_path)
        except Exception as exc:  # pragma: no cover - defensive validation path
            return (
                CheckResult(
                    name="blender_probe",
                    status="fail",
                    summary="Blender worker returned invalid JSON probe",
                    detail=str(exc),
                ),
                None,
            )

    devices = ", ".join(f"{d.device_type}:{d.name}" for d in probe.compute_devices) or "CPU"
    cycles_label = "Cycles ready" if probe.cycles_available else "Cycles unavailable"
    status: CheckStatus = "pass" if probe.cycles_available else "fail"
    return (
        CheckResult(
            name="blender_probe",
            status=status,
            summary=f"Subprocess OK | Blender {probe.blender_version} | {cycles_label}",
            detail=(
                f"Selected: {probe.selected_backend} ({probe.selected_device}) | "
                f"Devices: {devices} | Worker license: {probe.worker_license}"
            ),
        ),
        probe,
    )


def run_doctor(repo_root: Path | None = None, probe_blender: bool = False) -> DoctorReport:
    """Run all Milestone 0 environment checks and return a structured report."""
    root = repo_root or find_repo_root()
    pinned = load_pinned_versions(root)
    system = collect_system_specs(root)

    checks: list[CheckResult] = [
        check_python(pinned),
        check_cli_tool("uv"),
        check_cli_tool("git"),
    ]

    blender_check, blender_bin = check_blender(pinned)
    checks.append(blender_check)
    checks.append(check_ffmpeg_tool("ffmpeg"))
    checks.append(check_ffmpeg_tool("ffprobe"))
    checks.append(check_disk_space(system, pinned))
    checks.append(check_dual_licenses(root))

    probe_result: ProbeResult | None = None
    if probe_blender:
        if blender_bin is None or blender_check.status != "pass":
            checks.append(
                CheckResult(
                    name="blender_probe",
                    status="fail",
                    summary="Skipped Blender worker probe because Blender check failed",
                )
            )
        else:
            probe_check, probe_result = probe_blender_worker(blender_bin, root)
            checks.append(probe_check)

    ok = all(item.status != "fail" for item in checks)
    return DoctorReport(
        ok=ok,
        system=system,
        pinned=pinned,
        checks=checks,
        blender_probe=probe_result,
    )
