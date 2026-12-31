# SPDX-License-Identifier: Apache-2.0
"""Streaming chunk-encode-verify-delete render pipeline with crash-safe resume."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, Field

from ezshot.assets_manager import load_all_cached_assets
from ezshot.audio import mix_audio_tracks, mux_audio_with_video
from ezshot.cache import compute_chunk_content_hash
from ezshot.config import MIN_FREE_DISK_GB
from ezshot.overlays import apply_overlays_to_video
from ezshot.paths import find_ffmpeg_executable, find_repo_root
from ezshot.project import FilmProject
from ezshot.quality import DevicePreference, QualityTier, RenderEngine, resolve_quality_profile
from ezshot.renderer import RenderError, ensure_disk_floor, render_chunk_frames


def ensure_external_export_dir(export_dir: Path, repo_root: Path | None = None) -> Path:
    """Reject export directories located inside the EzShot installation folder."""
    resolved_export = export_dir.resolve()
    root = (repo_root or find_repo_root()).resolve()
    if resolved_export == root or resolved_export.is_relative_to(root):
        raise ValueError(
            f"Export folder {resolved_export} is inside the EzShot installation folder ({root}). "
            "Choose a folder outside EzShot (for example, C:\\Users\\You\\Videos\\EzShot)."
        )
    return resolved_export


class ChunkSpec(BaseModel):
    """Frame range metadata for one chunk."""

    chunk_index: int = Field(ge=0)
    frame_start: int = Field(ge=1)
    frame_end: int = Field(ge=1)

    @property
    def frame_count(self) -> int:
        return self.frame_end - self.frame_start + 1

    @property
    def chunk_id(self) -> str:
        return f"chunk_{self.chunk_index:04d}"


class VerifiedChunk(BaseModel):
    """Checkpoint record written atomically after a chunk is encoded and verified."""

    chunk_id: str
    frame_start: int
    frame_end: int
    frame_count: int
    segment_path: str
    frames_deleted: bool
    content_hash: str | None = None


class RenderCheckpoint(BaseModel):
    """Crash-resume state for a film render."""

    project_name: str
    quality: QualityTier
    fps: int
    total_frames: int
    completed_chunks: dict[str, VerifiedChunk] = Field(default_factory=dict)


def split_chunks(total_frames: int, fps: int, chunk_seconds: float) -> list[ChunkSpec]:
    """Split total_frames into contiguous chunks of roughly chunk_seconds."""
    if total_frames < 1:
        raise ValueError("total_frames must be >= 1")
    frames_per_chunk = max(1, round(fps * chunk_seconds))
    chunk_count = math.ceil(total_frames / frames_per_chunk)
    chunks: list[ChunkSpec] = []
    for idx in range(chunk_count):
        start = idx * frames_per_chunk + 1
        end = min(total_frames, (idx + 1) * frames_per_chunk)
        chunks.append(ChunkSpec(chunk_index=idx, frame_start=start, frame_end=end))
    return chunks


def _load_checkpoint(path: Path, project: FilmProject, quality: QualityTier) -> RenderCheckpoint:
    if path.is_file():
        return RenderCheckpoint.model_validate_json(path.read_text(encoding="utf-8"))
    return RenderCheckpoint(
        project_name=project.name,
        quality=quality,
        fps=project.output.fps,
        total_frames=project.output.total_frames,
    )


def _save_checkpoint_atomic(checkpoint: RenderCheckpoint, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(checkpoint.model_dump_json(indent=2), encoding="utf-8")
    tmp_path.replace(path)


def encode_chunk_with_ffmpeg(
    frames_dir: Path,
    frame_start: int,
    fps: int,
    segment_path: Path,
    ffmpeg_bin: Path | None = None,
    preset: str = "medium",
) -> Path:
    """Encode PNG sequence chunk_frames/frame_%04d.png into an H.264 MP4 segment."""
    exe = ffmpeg_bin or find_ffmpeg_executable("ffmpeg")
    if not exe:
        raise RenderError("ffmpeg not found. Run `ezshot doctor` for install instructions.")

    segment_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(exe),
        "-y",
        "-framerate",
        str(fps),
        "-start_number",
        str(frame_start),
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(segment_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not segment_path.is_file():
        tail = (proc.stderr or proc.stdout or "")[-800:]
        raise RenderError(f"FFmpeg chunk encode failed (exit {proc.returncode}):\n{tail}")
    return segment_path


def verify_video_with_ffprobe(
    video_path: Path,
    expected_frames: int,
    expected_width: int,
    expected_height: int,
    ffprobe_bin: Path | None = None,
) -> None:
    """Verify encoded video readability, resolution, and exact frame count with ffprobe."""
    exe = ffprobe_bin or find_ffmpeg_executable("ffprobe")
    if not exe:
        raise RenderError("ffprobe not found. Run `ezshot doctor` for install instructions.")
    if not video_path.is_file():
        raise RenderError(f"Encoded segment missing: {video_path}")

    cmd = [
        str(exe),
        "-v",
        "error",
        "-count_frames",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,nb_read_frames,codec_name",
        "-of",
        "json",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RenderError(f"ffprobe failed on {video_path}: {proc.stderr[-500:]}")

    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    if not streams:
        raise RenderError(f"No video stream found in {video_path}")

    stream = streams[0]
    width = int(stream.get("width", 0))
    height = int(stream.get("height", 0))
    frames = int(stream.get("nb_read_frames", 0))
    if width != expected_width or height != expected_height:
        raise RenderError(
            f"Resolution mismatch in {video_path}: got {width}x{height}, "
            f"expected {expected_width}x{expected_height}"
        )
    if frames != expected_frames:
        raise RenderError(
            f"Frame count mismatch in {video_path}: got {frames}, expected {expected_frames}"
        )


def concatenate_segments(
    segments: list[Path],
    output_mp4: Path,
    ffmpeg_bin: Path | None = None,
) -> Path:
    """Concatenate verified H.264 MP4 chunk segments losslessly with FFmpeg concat demuxer."""
    exe = ffmpeg_bin or find_ffmpeg_executable("ffmpeg")
    if not exe:
        raise RenderError("ffmpeg not found.")
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    concat_file = output_mp4.parent / ".concat_list.txt"
    lines = [f"file '{seg.resolve().as_posix()}'" for seg in segments]
    concat_file.write_text("\n".join(lines), encoding="utf-8")
    try:
        cmd = [
            str(exe),
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not output_mp4.is_file():
            raise RenderError(f"FFmpeg concat failed: {proc.stderr[-800:]}")
    finally:
        concat_file.unlink(missing_ok=True)
    return output_mp4


ChunkRenderFn = Callable[[ChunkSpec, Path], None]


def render_project_chunked(
    project: FilmProject,
    export_dir: Path,
    quality: QualityTier,
    *,
    samples_override: int | None = None,
    resolution_override: tuple[int, int] | None = None,
    engine_override: RenderEngine | None = None,
    device_override: DevicePreference | None = None,
    min_free_gb: float = MIN_FREE_DISK_GB,
    chunk_render_fn: ChunkRenderFn | None = None,
    repo_root: Path | None = None,
) -> Path:
    """Render project chunk by chunk, encode, verify, delete temp frames, then assemble."""
    root = repo_root or find_repo_root()
    export_dir = ensure_external_export_dir(export_dir, repo_root=root)
    work_dir = export_dir / ".work" / f"{project.name}_{quality}"
    segments_dir = work_dir / "segments"
    checkpoint_path = work_dir / "checkpoint.json"
    segments_dir.mkdir(parents=True, exist_ok=True)

    profile = resolve_quality_profile(
        quality,
        samples_override=samples_override,
        resolution_override=resolution_override,
        engine_override=engine_override,
        device_override=device_override,
    )
    assets = load_all_cached_assets(root)
    encode_preset = "fast" if quality == "draft" else "medium"
    chunks = split_chunks(
        total_frames=project.output.total_frames,
        fps=project.output.fps,
        chunk_seconds=project.output.chunk_seconds,
    )
    checkpoint = _load_checkpoint(checkpoint_path, project, quality)

    ordered_segments: list[Path] = []
    for chunk in chunks:
        segment_path = segments_dir / f"{chunk.chunk_id}.mp4"
        chunk_hash = compute_chunk_content_hash(
            project.model_dump(),
            profile.model_dump(),
            chunk.frame_start,
            chunk.frame_end,
            assets=assets,
        )
        existing = checkpoint.completed_chunks.get(chunk.chunk_id)
        if (
            existing
            and existing.content_hash == chunk_hash
            and Path(existing.segment_path).is_file()
        ):
            ordered_segments.append(Path(existing.segment_path))
            continue

        ensure_disk_floor(export_dir, min_free_gb=min_free_gb)
        temp_frames_dir = work_dir / "tmp_frames" / chunk.chunk_id
        if temp_frames_dir.exists():
            shutil.rmtree(temp_frames_dir)
        temp_frames_dir.mkdir(parents=True, exist_ok=True)

        if chunk_render_fn is not None:
            chunk_render_fn(chunk, temp_frames_dir)
        else:
            render_chunk_frames(
                shot_id=chunk.chunk_id,
                project=project,
                quality=quality,
                frame_start=chunk.frame_start,
                frame_end=chunk.frame_end,
                output_dir=temp_frames_dir,
                samples_override=samples_override,
                resolution_override=resolution_override,
                engine_override=engine_override,
                device_override=device_override,
                min_free_gb=min_free_gb,
                repo_root=root,
            )

        encode_chunk_with_ffmpeg(
            frames_dir=temp_frames_dir,
            frame_start=chunk.frame_start,
            fps=project.output.fps,
            segment_path=segment_path,
            preset=encode_preset,
        )
        verify_video_with_ffprobe(
            video_path=segment_path,
            expected_frames=chunk.frame_count,
            expected_width=profile.width,
            expected_height=profile.height,
        )

        # Delete ONLY this chunk's temporary frames after ffprobe verification passes.
        shutil.rmtree(temp_frames_dir)

        checkpoint.completed_chunks[chunk.chunk_id] = VerifiedChunk(
            chunk_id=chunk.chunk_id,
            frame_start=chunk.frame_start,
            frame_end=chunk.frame_end,
            frame_count=chunk.frame_count,
            segment_path=str(segment_path),
            frames_deleted=True,
            content_hash=chunk_hash,
        )
        _save_checkpoint_atomic(checkpoint, checkpoint_path)
        ordered_segments.append(segment_path)

    final_mp4 = export_dir / f"{project.name}_{quality}.mp4"
    video_target = (
        work_dir / f"{project.name}_{quality}_video_only.mp4" if project.scene.audio else final_mp4
    )
    if project.scene.overlays:
        raw_mp4 = work_dir / f"{project.name}_{quality}_raw.mp4"
        concatenate_segments(ordered_segments, raw_mp4)
        apply_overlays_to_video(
            raw_mp4,
            video_target,
            project.scene.overlays,
            width=profile.width,
            height=profile.height,
        )
    else:
        concatenate_segments(ordered_segments, video_target)
    verify_video_with_ffprobe(
        video_path=video_target,
        expected_frames=project.output.total_frames,
        expected_width=profile.width,
        expected_height=profile.height,
    )
    if project.scene.audio:
        master_wav = work_dir / f"{project.name}_{quality}_master_48k.wav"
        mix_audio_tracks(
            project.scene.audio,
            duration_seconds=project.output.duration_seconds,
            output_wav=master_wav,
        )
        mux_audio_with_video(video_target, master_wav, final_mp4)
    return final_mp4
