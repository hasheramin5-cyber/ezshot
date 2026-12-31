# SPDX-License-Identifier: Apache-2.0
"""Subprocess orchestration for still renders and real hardware benchmarks."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from ezshot.assets_manager import load_all_cached_assets
from ezshot.config import MIN_FREE_DISK_GB, load_pinned_versions
from ezshot.doctor import collect_system_specs
from ezshot.overlays import apply_overlays_to_image
from ezshot.paths import (
    find_blender_executable,
    find_blender_worker_script,
    find_repo_root,
)
from ezshot.project import FilmProject
from ezshot.quality import (
    QUALITY_PROFILES,
    DevicePreference,
    QualityTier,
    RenderEngine,
    resolve_quality_profile,
)
from ezshot.worker_protocol import (
    BenchmarkReport,
    BenchmarkSample,
    ChunkRenderRequest,
    ChunkRenderResult,
    StillRenderRequest,
    StillRenderResult,
    read_json_model,
    write_json_model,
)

PROJECTION_DURATIONS_SECONDS: dict[str, int] = {
    "5s": 5,
    "10s": 10,
    "1m": 60,
    "5m": 300,
    "30m": 1800,
    "60m": 3600,
}


class DiskSpaceError(RuntimeError):
    """Raised when available disk space falls below EzShot's safety floor."""


class RenderError(RuntimeError):
    """Raised when the external Blender renderer worker fails."""


def ensure_disk_floor(target_dir: Path, min_free_gb: float = MIN_FREE_DISK_GB) -> float:
    """Verify target_dir has at least min_free_gb free space; return free GB."""
    check_path = target_dir if target_dir.exists() else target_dir.parent
    while not check_path.exists() and check_path != check_path.parent:
        check_path = check_path.parent
    usage = shutil.disk_usage(check_path)
    free_gb = usage.free / (1024**3)
    if free_gb < min_free_gb:
        raise DiskSpaceError(
            f"Low disk space at {check_path}: {free_gb:.2f} GB free, "
            f"minimum safety floor is {min_free_gb:.2f} GB. Render stopped safely."
        )
    return free_gb


def _resolve_blender_and_worker(repo_root: Path | None = None) -> tuple[Path, Path]:
    root = repo_root or find_repo_root()
    pinned = load_pinned_versions(root)
    blender_bin = find_blender_executable(pinned.blender_lts_series)
    if not blender_bin:
        raise RenderError(
            f"Blender {pinned.blender_lts_series}.x LTS not found. "
            "Run `ezshot doctor` for install instructions."
        )
    worker_script = find_blender_worker_script(root)
    if not worker_script.is_file():
        raise RenderError(f"Blender worker script missing: {worker_script}")
    return blender_bin, worker_script


def _run_blender_worker(
    blender_bin: Path,
    worker_script: Path,
    mode: str,
    spec_path: Path,
    result_path: Path,
    timeout: int = 900,
) -> None:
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
        mode,
        "--spec",
        str(spec_path),
        "--out",
        str(result_path),
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0 or not result_path.is_file():
        tail = (proc.stderr or proc.stdout or "")[-1200:]
        raise RenderError(f"Blender worker ({mode}) failed with exit {proc.returncode}:\n{tail}")


def render_still(
    project: FilmProject,
    at_seconds: float,
    quality: QualityTier,
    out_png: Path,
    *,
    samples_override: int | None = None,
    resolution_override: tuple[int, int] | None = None,
    engine_override: RenderEngine | None = None,
    device_override: DevicePreference | None = None,
    repo_root: Path | None = None,
    min_free_gb: float = MIN_FREE_DISK_GB,
    timeout: int = 600,
) -> StillRenderResult:
    """Render a single still frame via the external GPL-3.0-or-later Blender worker."""
    root = repo_root or find_repo_root()
    ensure_disk_floor(out_png.parent, min_free_gb=min_free_gb)
    blender_bin, worker_script = _resolve_blender_and_worker(root)

    profile = resolve_quality_profile(
        quality,
        samples_override=samples_override,
        resolution_override=resolution_override,
        engine_override=engine_override,
        device_override=device_override,
    )
    out_png = out_png.resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ezshot_still_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        spec_path = tmp_path / "still_spec.json"
        result_path = tmp_path / "still_result.json"
        request = StillRenderRequest(
            project=project,
            profile=profile,
            at_seconds=at_seconds,
            output_png=str(out_png),
            assets=load_all_cached_assets(root),
        )
        write_json_model(request, spec_path)
        _run_blender_worker(
            blender_bin,
            worker_script,
            mode="still",
            spec_path=spec_path,
            result_path=result_path,
            timeout=timeout,
        )
        result = read_json_model(StillRenderResult, result_path)

    if not out_png.is_file():
        raise RenderError(f"Blender worker succeeded but output PNG missing: {out_png}")
    if project.scene.overlays:
        apply_overlays_to_image(out_png, project.scene.overlays, at_seconds)
    return result


def render_chunk_frames(
    shot_id: str,
    project: FilmProject,
    quality: QualityTier,
    frame_start: int,
    frame_end: int,
    output_dir: Path,
    *,
    samples_override: int | None = None,
    resolution_override: tuple[int, int] | None = None,
    engine_override: RenderEngine | None = None,
    device_override: DevicePreference | None = None,
    repo_root: Path | None = None,
    min_free_gb: float = MIN_FREE_DISK_GB,
    timeout: int = 1800,
) -> ChunkRenderResult:
    """Render a frame range for one chunk via a fresh Blender subprocess."""
    root = repo_root or find_repo_root()
    ensure_disk_floor(output_dir, min_free_gb=min_free_gb)
    blender_bin, worker_script = _resolve_blender_and_worker(root)

    profile = resolve_quality_profile(
        quality,
        samples_override=samples_override,
        resolution_override=resolution_override,
        engine_override=engine_override,
        device_override=device_override,
    )
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ezshot_chunk_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        spec_path = tmp_path / "chunk_spec.json"
        result_path = tmp_path / "chunk_result.json"
        request = ChunkRenderRequest(
            shot_id=shot_id,
            project=project,
            profile=profile,
            frame_start=frame_start,
            frame_end=frame_end,
            output_dir=str(output_dir),
            assets=load_all_cached_assets(root),
        )
        request.validate_frame_range()
        write_json_model(request, spec_path)
        _run_blender_worker(
            blender_bin,
            worker_script,
            mode="chunk",
            spec_path=spec_path,
            result_path=result_path,
            timeout=timeout,
        )
        return read_json_model(ChunkRenderResult, result_path)


def _project_minutes(sec_per_frame: float, fps: int) -> dict[str, float]:
    return {
        label: round((sec_per_frame * fps * duration) / 60.0, 2)
        for label, duration in PROJECTION_DURATIONS_SECONDS.items()
    }


def _estimate_standard_spf(draft_spf: float, cinema_spf: float) -> float:
    """Interpolate standard tier sec/frame from measured draft and cinema pixels*samples."""
    draft_p = QUALITY_PROFILES["draft"]
    std_p = QUALITY_PROFILES["standard"]
    cin_p = QUALITY_PROFILES["cinema"]

    draft_work = draft_p.width * draft_p.height * draft_p.samples
    std_work = std_p.width * std_p.height * std_p.samples
    cin_work = cin_p.width * cin_p.height * cin_p.samples

    if cin_work <= draft_work:
        return draft_spf
    ratio = (std_work - draft_work) / (cin_work - draft_work)
    return max(draft_spf, draft_spf + ratio * (cinema_spf - draft_spf))


def run_benchmark(
    project: FilmProject,
    out_dir: Path,
    at_seconds: float = 2.5,
    *,
    repo_root: Path | None = None,
    min_free_gb: float = MIN_FREE_DISK_GB,
) -> BenchmarkReport:
    """Measure 1 draft frame and 1 cinema frame on this machine and project render times."""
    root = repo_root or find_repo_root()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    ensure_disk_floor(out_dir, min_free_gb=min_free_gb)

    sys_info = collect_system_specs(out_dir)
    fps = project.output.fps

    draft_png = out_dir / "benchmark_draft.png"
    t0 = time.perf_counter()
    draft_res = render_still(
        project,
        at_seconds=at_seconds,
        quality="draft",
        out_png=draft_png,
        repo_root=root,
        min_free_gb=min_free_gb,
    )
    draft_wall = round(time.perf_counter() - t0, 2)

    cinema_png = out_dir / "benchmark_cinema.png"
    t1 = time.perf_counter()
    cinema_res = render_still(
        project,
        at_seconds=at_seconds,
        quality="cinema",
        out_png=cinema_png,
        repo_root=root,
        min_free_gb=min_free_gb,
        timeout=2400,
    )
    cinema_wall = round(time.perf_counter() - t1, 2)

    std_profile = QUALITY_PROFILES["standard"]
    std_est = round(_estimate_standard_spf(draft_wall, cinema_wall), 2)

    samples = [
        BenchmarkSample(
            tier="draft",
            measured=True,
            estimation_note=(
                "Measured wall-clock including Blender startup "
                f"({draft_res.elapsed_seconds:.2f}s render)."
            ),
            width=draft_res.width,
            height=draft_res.height,
            samples=draft_res.samples,
            seconds_per_frame=draft_wall,
            output_png=str(draft_png),
            projected_minutes=_project_minutes(draft_wall, fps),
        ),
        BenchmarkSample(
            tier="standard",
            measured=False,
            estimation_note=(
                "Interpolated from draft and cinema pixels x samples (not separately timed)."
            ),
            width=std_profile.width,
            height=std_profile.height,
            samples=std_profile.samples,
            seconds_per_frame=std_est,
            output_png=None,
            projected_minutes=_project_minutes(std_est, fps),
        ),
        BenchmarkSample(
            tier="cinema",
            measured=True,
            estimation_note=(
                "Measured wall-clock including Blender startup "
                f"({cinema_res.elapsed_seconds:.2f}s render)."
            ),
            width=cinema_res.width,
            height=cinema_res.height,
            samples=cinema_res.samples,
            seconds_per_frame=cinema_wall,
            output_png=str(cinema_png),
            projected_minutes=_project_minutes(cinema_wall, fps),
        ),
    ]

    report = BenchmarkReport(
        project_name=project.name,
        fps=fps,
        at_seconds=at_seconds,
        ram_total_gb=sys_info.ram_total_gb,
        ram_available_gb=sys_info.ram_available_gb,
        disk_free_gb=sys_info.disk_free_gb,
        samples=samples,
    )
    write_json_model(report, out_dir / "benchmark_report.json")
    return report
