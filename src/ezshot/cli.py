# SPDX-License-Identifier: Apache-2.0
"""Command-line interface for EzShot."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated

import typer

from ezshot import __version__
from ezshot.assets_manager import AssetKind, fetch_polyhaven_by_id
from ezshot.chunk_pipeline import ensure_external_export_dir, render_project_chunked
from ezshot.config import load_pinned_versions
from ezshot.doctor import DoctorReport, run_doctor
from ezshot.inspect_frame import inspect_frame
from ezshot.paths import find_repo_root
from ezshot.project import load_project
from ezshot.quality import DevicePreference, QualityTier, RenderEngine
from ezshot.renderer import render_still, run_benchmark
from ezshot.scene import get_scene_catalog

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


@app.command()
def catalog(
    json_output: Annotated[bool, typer.Option("--json", help="Print catalog as JSON.")] = False,
) -> None:
    """List supported scene primitives, materials, lights, animations, overlays, and audio."""
    data = get_scene_catalog()
    if json_output:
        typer.echo(json.dumps(data, indent=2))
        return
    typer.echo(f"EzShot scene catalog (schema {data['schema_version']})")
    typer.echo(f"  objects:   {', '.join(data['objects']['kinds'])}")
    typer.echo(f"  materials: {', '.join(data['materials']['kinds'])}")
    typer.echo(f"  lights:    {', '.join(data['lights']['kinds'])}")
    typer.echo(f"  sky:       {', '.join(data['world']['sky_presets'])}")
    typer.echo(f"  overlays:  {', '.join(data['overlays']['positions'])}")
    typer.echo(f"  audio:     {', '.join(data['audio']['kinds'])}")
    typer.echo(f"  easing:    {', '.join(data['easing_modes'])}")


@app.command()
def validate(
    project_file: Annotated[Path, typer.Argument(help="Path to film project YAML file.")],
) -> None:
    """Validate a film project YAML file without starting Blender."""
    project = load_project(project_file)
    typer.echo(
        f"VALID {project.name}: {project.output.duration_seconds}s @ {project.output.fps} fps "
        f"({project.output.total_frames} frames), "
        f"{len(project.scene.objects)} objects, {len(project.scene.lights)} lights, "
        f"{len(project.scene.overlays)} overlays, {len(project.scene.audio)} audio tracks"
    )


@app.command()
def still(
    project_file: Annotated[Path, typer.Argument(help="Path to film project YAML file.")],
    at: Annotated[float, typer.Option("--at", help="Timestamp in seconds.")] = 1.0,
    quality: Annotated[
        QualityTier,
        typer.Option("--quality", help="draft (480p), standard (720p), cinema (1080p), or 2k."),
    ] = "standard",
    out: Annotated[Path, typer.Option("--out", help="Output PNG path.")] = ...,  # type: ignore[assignment]
    overrides: Annotated[
        list[str] | None,
        typer.Option("--set", help="Dotted key=value override (e.g. camera.lens_mm=85)."),
    ] = None,
    engine: Annotated[
        RenderEngine | None,
        typer.Option("--engine", help="Override render engine: cycles, cycles_fast, or eevee."),
    ] = None,
    device: Annotated[
        DevicePreference | None,
        typer.Option("--device", help="Compute device: auto, gpu, or cpu."),
    ] = None,
    samples: Annotated[
        int | None, typer.Option("--samples", help="Override Cycles sample count.")
    ] = None,
    width: Annotated[int | None, typer.Option("--width", help="Override image width.")] = None,
    height: Annotated[int | None, typer.Option("--height", help="Override image height.")] = None,
) -> None:
    """Render one still frame for visual review and parameter tuning."""
    project = load_project(project_file, overrides=overrides or None)
    if (width is None) != (height is None):
        raise typer.BadParameter("Provide both --width and --height together.")
    res_override = (width, height) if width is not None and height is not None else None
    result = render_still(
        project,
        at_seconds=at,
        quality=quality,
        out_png=out,
        samples_override=samples,
        resolution_override=res_override,
        engine_override=engine,
        device_override=device,
    )
    typer.echo(
        f"Rendered {result.output_png} [{result.engine}/{result.compute_backend}] "
        f"({result.width}x{result.height}, {result.samples} samples) "
        f"in {result.elapsed_seconds:.2f}s"
    )


@app.command()
def inspect(
    image_path: Annotated[Path, typer.Argument(help="Path to rendered PNG frame.")],
    json_output: Annotated[bool, typer.Option("--json", help="Print QA report as JSON.")] = False,
) -> None:
    """Run automated brightness, clipping, sharpness, and warmth checks on a frame."""
    report = inspect_frame(image_path)
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
    else:
        status = "PASS" if report.passed else "FAIL"
        typer.echo(f"[{status}] {report.path} ({report.width}x{report.height})")
        typer.echo(
            f"  luma: mean={report.mean_luma:.3f} p01={report.p01_luma:.3f} "
            f"p50={report.p50_luma:.3f} p99={report.p99_luma:.3f}"
        )
        typer.echo(
            f"  crushed_black={report.crushed_black_pct:.2f}% "
            f"clipped_white={report.clipped_white_pct:.2f}% "
            f"sharpness={report.sharpness_score:.2f} warmth={report.warmth_ratio:.3f}"
        )
        for warning in report.warnings:
            typer.echo(f"  warning: {warning}")
    if not report.passed:
        raise typer.Exit(code=1)


@app.command()
def benchmark(
    project_file: Annotated[Path, typer.Argument(help="Path to film project YAML file.")],
    at: Annotated[
        float, typer.Option("--at", help="Timestamp in seconds for benchmark frame.")
    ] = 1.0,
    out_dir: Annotated[
        Path,
        typer.Option("--out-dir", help="External folder to save benchmark frames and JSON."),
    ] = ...,  # type: ignore[assignment]
    json_output: Annotated[bool, typer.Option("--json", help="Print report as JSON.")] = False,
) -> None:
    """Measure 1 draft frame and 1 cinema frame on this machine and project render times."""
    safe_dir = ensure_external_export_dir(out_dir)
    project = load_project(project_file)
    report = run_benchmark(project, out_dir=safe_dir, at_seconds=at)
    if json_output:
        typer.echo(report.model_dump_json(indent=2))
        return
    typer.echo(f"Benchmark: {report.project_name} @ {report.at_seconds:.2f}s ({report.fps} fps)")
    typer.echo(
        f"RAM: {report.ram_total_gb} GB total ({report.ram_available_gb} GB free) | "
        f"Disk free: {report.disk_free_gb} GB"
    )
    typer.echo("")
    for sample in report.samples:
        kind = "MEASURED" if sample.measured else "ESTIMATE"
        est_5s = sample.projected_minutes.get("5s", 0.0)
        est_1m = sample.projected_minutes.get("1m", 0.0)
        est_15m = sample.projected_minutes.get("15m", 0.0)
        typer.echo(
            f"[{kind}] {sample.tier.upper():8s} {sample.width}x{sample.height} "
            f"@ {sample.samples} spp: {sample.seconds_per_frame:.2f}s/frame | "
            f"5s={est_5s:.1f}m | 1m={est_1m:.1f}m | 15m={est_15m:.0f}m"
        )
        if sample.estimation_note:
            typer.echo(f"           {sample.estimation_note}")


@app.command()
def render(
    project_file: Annotated[Path, typer.Argument(help="Path to film project YAML file.")],
    export_dir: Annotated[
        Path | None,
        typer.Option("--export", help="Export folder outside the EzShot install folder."),
    ] = None,
    quality: Annotated[
        QualityTier,
        typer.Option("--quality", help="draft (480p), standard (720p), cinema (1080p), or 2k."),
    ] = "standard",
    engine: Annotated[
        RenderEngine | None,
        typer.Option("--engine", help="Override render engine: cycles, cycles_fast, or eevee."),
    ] = None,
    device: Annotated[
        DevicePreference | None,
        typer.Option("--device", help="Compute device: auto, gpu, or cpu."),
    ] = None,
    samples: Annotated[
        int | None, typer.Option("--samples", help="Override Cycles sample count.")
    ] = None,
    width: Annotated[int | None, typer.Option("--width", help="Override video width.")] = None,
    height: Annotated[int | None, typer.Option("--height", help="Override video height.")] = None,
    fps: Annotated[int | None, typer.Option("--fps", help="Override output frame rate.")] = None,
) -> None:
    """Render project chunk-by-chunk (encode, verify, delete temp frames, assemble)."""
    if export_dir is None:
        if sys.stdin.isatty():
            raw = typer.prompt(
                "Where should EzShot save the finished video? (Must be outside the EzShot folder)"
            )
            export_dir = Path(raw.strip().strip('"'))
        else:
            raise typer.BadParameter(
                "Missing --export folder. Ask the user where to save the video outside EzShot."
            )
    ensure_external_export_dir(export_dir)

    overrides = [f"output.fps={fps}"] if fps is not None else None
    project = load_project(project_file, overrides=overrides)
    if (width is None) != (height is None):
        raise typer.BadParameter("Provide both --width and --height together.")
    res_override = (width, height) if width is not None and height is not None else None
    final_mp4 = render_project_chunked(
        project,
        export_dir=export_dir,
        quality=quality,
        samples_override=samples,
        resolution_override=res_override,
        engine_override=engine,
        device_override=device,
    )
    typer.echo(f"Finished video written to {final_mp4}")


@app.command("fetch-asset")
def fetch_asset(
    asset_id: Annotated[str, typer.Argument(help="Poly Haven asset ID (e.g. brown_planks_09).")],
    kind: Annotated[
        AssetKind, typer.Option("--kind", help="Asset type: hdri, texture, or model.")
    ] = ...,  # type: ignore[assignment]
    resolution: Annotated[
        str, typer.Option("--resolution", help="Resolution (1k, 2k, 4k).")
    ] = "2k",
    purpose: Annotated[
        str, typer.Option("--purpose", help="Short note describing where the asset is used.")
    ] = "Scene asset",
) -> None:
    """Download one CC0 Poly Haven asset and record its license in CREDITS.md."""
    root = find_repo_root()
    credit = fetch_polyhaven_by_id(root, asset_id, kind, resolution=resolution, purpose=purpose)
    typer.echo(f"Fetched {credit.asset_id} ({credit.license}) and updated CREDITS.md.")


@app.command()
def voices() -> None:
    """List the supported English offline TTS voice and its license."""
    from ezshot.voice import list_voices

    typer.echo("EzShot offline English voice (sherpa-onnx Apache-2.0 engine):")
    for entry in list_voices():
        safe = "COMMERCIAL OK" if entry.commercial_safe else "CAVEAT"
        typer.echo(f"  [{safe:13s}] {entry.voice_id:16s} ({entry.language}) {entry.license}")
        typer.echo(f"                  {entry.label}")


@app.command()
def speak(
    text: Annotated[str, typer.Argument(help="Sentence to synthesize offline.")],
    voice: Annotated[str, typer.Option("--voice", help="Voice ID from `ezshot voices`.")] = (
        "en_af_heart"
    ),
    out: Annotated[Path, typer.Option("--out", help="External output WAV path.")] = ...,  # type: ignore[assignment]
    speed: Annotated[float, typer.Option("--speed", help="Speaking speed multiplier.")] = 1.0,
) -> None:
    """Generate a 48 kHz voiceover WAV file outside the EzShot installation folder."""
    from ezshot.voice import synthesize_speech

    safe_out = ensure_external_export_dir(out.parent) / out.name
    synthesize_speech(text, voice, safe_out, speed=speed)
    typer.echo(f"Saved voiceover to {safe_out}")
