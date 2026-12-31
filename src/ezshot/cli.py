# SPDX-License-Identifier: Apache-2.0
"""Command-line interface for EzShot."""

from __future__ import annotations

import typer

from ezshot import __version__
from ezshot.config import load_pinned_versions
from ezshot.doctor import DoctorReport, run_doctor
from ezshot.paths import find_repo_root

app = typer.Typer(
    name="ezshot",
    help="EzShot: open, code-first film studio built on Blender Cycles and FFmpeg.",
    no_args_is_help=True,
)


def _format_report(report: DoctorReport) -> str:
    sys_info = report.system
    ram_text = (
        f"{sys_info.ram_total_gb:.1f} GB total ({sys_info.ram_available_gb:.1f} GB free)"
        if sys_info.ram_total_gb is not None and sys_info.ram_available_gb is not None
        else "unknown"
    )
    lines = [
        f"EzShot {__version__} environment check",
        f"System: {sys_info.os_name} {sys_info.os_release} ({sys_info.machine}), "
        f"{sys_info.cpu_threads} threads, RAM {ram_text}",
        "",
    ]
    for item in report.checks:
        tag = item.status.upper().ljust(4)
        lines.append(f"[{tag}] {item.name}: {item.summary}")
        if item.detail:
            lines.append(f"       {item.detail}")
        if item.remediation:
            lines.append(f"       Fix: {item.remediation}")
    lines.append("")
    lines.append("Result: PASS" if report.ok else "Result: FAIL")
    return "\n".join(lines)


@app.command()
def version() -> None:
    """Print EzShot version and pinned external tool targets."""
    pinned = load_pinned_versions(find_repo_root())
    typer.echo(f"ezshot {__version__}")
    typer.echo(
        f"targets: python>={pinned.python_min}, "
        f"blender={pinned.blender_lts_series}.x LTS (tested {pinned.blender_tested_version}), "
        f"ffmpeg (tested {pinned.ffmpeg_tested_version}), "
        f"min_free_disk_gb={pinned.min_free_disk_gb}"
    )


@app.command()
def doctor(
    json_output: bool = typer.Option(False, "--json", help="Print report as JSON."),
    probe_blender: bool = typer.Option(
        False,
        "--probe-blender",
        help="Run renderers/blender_worker/worker.py in headless Blender to verify subprocess IPC.",
    ),
) -> None:
    """Check local tools, hardware, disk floor, licenses, and optional Blender worker probe."""
    report = run_doctor(probe_blender=probe_blender)
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
    else:
        typer.echo(_format_report(report))
    if not report.ok:
        raise typer.Exit(code=1)
