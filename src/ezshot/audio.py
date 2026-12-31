# SPDX-License-Identifier: Apache-2.0
"""48 kHz stereo audio mixer, voice-activated music ducking, loudnorm, and MP4 muxer."""

from __future__ import annotations

import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from ezshot.paths import find_ffmpeg_executable
from ezshot.scene import AudioTrackSpec

SAMPLE_RATE = 48_000
CHANNELS = 2
DUCK_DB = -10.0


def _db_to_linear(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def decode_audio_to_f32_stereo(
    input_path: Path,
    ffmpeg_bin: Path | None = None,
) -> np.ndarray:
    """Decode any audio file (.wav, .mp3, .m4a, .flac, .ogg) to 48 kHz stereo float32."""
    if not input_path.is_file():
        raise FileNotFoundError(f"Audio clip not found: {input_path}")
    exe = ffmpeg_bin or find_ffmpeg_executable("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg not found. Cannot decode audio clips.")

    with tempfile.TemporaryDirectory(prefix="ezshot_dec_") as tmp_dir:
        wav_path = Path(tmp_dir) / "decoded.wav"
        cmd = [
            str(exe),
            "-y",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            str(CHANNELS),
            "-ar",
            str(SAMPLE_RATE),
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not wav_path.is_file():
            raise RuntimeError(f"FFmpeg audio decode failed for {input_path}: {proc.stderr[-500:]}")
        return read_wav_f32_stereo(wav_path)


def read_wav_f32_stereo(wav_path: Path) -> np.ndarray:
    """Read a PCM16 WAV file into shape (samples, 2) float32 in [-1.0, 1.0]."""
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sr != SAMPLE_RATE:
        raise ValueError(f"Expected {SAMPLE_RATE} Hz WAV, got {sr} Hz: {wav_path}")
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        return np.stack([pcm, pcm], axis=1)
    if ch == 2:
        return pcm.reshape(-1, 2)
    return pcm.reshape(-1, ch)[:, :2]


def write_wav_f32_stereo(samples: np.ndarray, wav_path: Path) -> Path:
    """Write shape (samples, 2) float32 array to 48 kHz stereo PCM16 WAV."""
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())
    return wav_path


def _apply_fades(clip: np.ndarray, fade_in_s: float, fade_out_s: float) -> np.ndarray:
    out = clip.copy()
    n = len(out)
    fin = min(n, max(0, round(fade_in_s * SAMPLE_RATE)))
    fout = min(n, max(0, round(fade_out_s * SAMPLE_RATE)))
    if fin > 0:
        out[:fin] *= np.linspace(0.0, 1.0, fin, dtype=np.float32)[:, None]
    if fout > 0:
        out[n - fout :] *= np.linspace(1.0, 0.0, fout, dtype=np.float32)[:, None]
    return out


def compute_ducking_envelope(
    voice_bus: np.ndarray,
    duck_db: float = DUCK_DB,
    attack_s: float = 0.08,
    release_s: float = 0.25,
    threshold: float = 0.008,
) -> np.ndarray:
    """Return smooth per-sample gain curve ducking music whenever voice is active."""
    total = len(voice_bus)
    if total == 0:
        return np.ones(0, dtype=np.float32)

    mono_abs = np.max(np.abs(voice_bus), axis=1)
    win = max(1, round(0.02 * SAMPLE_RATE))
    # Boxcar RMS envelope via cumulative sum.
    pad = np.zeros(win, dtype=np.float32)
    sq = np.concatenate([pad, mono_abs * mono_abs])
    csum = np.cumsum(sq)
    rms = np.sqrt(np.maximum(0.0, (csum[win:] - csum[:-win]) / float(win)))
    active = (rms > threshold).astype(np.float32)

    target_gain = np.where(active > 0.5, _db_to_linear(duck_db), 1.0).astype(np.float32)
    # Smooth with asymmetric attack/release low-pass filter on 10ms blocks for speed.
    block = max(1, round(0.01 * SAMPLE_RATE))
    env = np.ones(total, dtype=np.float32)
    g_cur = 1.0
    a_coef = float(np.exp(-block / max(1.0, attack_s * SAMPLE_RATE)))
    r_coef = float(np.exp(-block / max(1.0, release_s * SAMPLE_RATE)))
    for start in range(0, total, block):
        end = min(total, start + block)
        tgt = float(np.min(target_gain[start:end]))
        coef = a_coef if tgt < g_cur else r_coef
        g_cur = coef * g_cur + (1.0 - coef) * tgt
        env[start:end] = g_cur
    return env


def mix_audio_tracks(
    tracks: list[AudioTrackSpec],
    duration_seconds: float,
    output_wav: Path,
    *,
    tts_resolver=None,
    normalize_loudness: bool = True,
    ffmpeg_bin: Path | None = None,
) -> Path:
    """Mix TTS, recordings, auto-ducked music, and SFX into a 48 kHz stereo WAV."""
    total_samples = max(1, round(duration_seconds * SAMPLE_RATE))
    voice_bus = np.zeros((total_samples, CHANNELS), dtype=np.float32)
    music_items: list[tuple[np.ndarray, int, bool]] = []
    sfx_bus = np.zeros((total_samples, CHANNELS), dtype=np.float32)

    exe = ffmpeg_bin or find_ffmpeg_executable("ffmpeg")

    with tempfile.TemporaryDirectory(prefix="ezshot_mix_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        for idx, track in enumerate(tracks):
            clip_path: Path | None = None
            if track.kind == "tts":
                if not track.text:
                    continue
                if tts_resolver is None:
                    from ezshot.voice import synthesize_speech

                    clip_path = tmp_path / f"tts_{idx}.wav"
                    synthesize_speech(track.text, track.voice or "en_af_heart", clip_path)
                else:
                    clip_path = Path(tts_resolver(track, tmp_path / f"tts_{idx}.wav"))
            elif track.file_path:
                clip_path = Path(track.file_path)

            if clip_path is None:
                continue

            clip = decode_audio_to_f32_stereo(clip_path, ffmpeg_bin=exe)
            clip = clip * _db_to_linear(track.gain_db)
            start_idx = max(0, round(track.start_s * SAMPLE_RATE))
            if start_idx >= total_samples:
                continue

            if track.kind == "music":
                if track.loop_to_duration and len(clip) > 0:
                    needed = total_samples - start_idx
                    repeats = (needed + len(clip) - 1) // len(clip)
                    clip = np.tile(clip, (repeats, 1))[:needed]
                clip = _apply_fades(clip, track.fade_in_s, track.fade_out_s)
                music_items.append((clip, start_idx, track.duck_under_voice))
            else:
                clip = _apply_fades(clip, track.fade_in_s, track.fade_out_s)
                end_idx = min(total_samples, start_idx + len(clip))
                seg = clip[: end_idx - start_idx]
                if track.kind in {"tts", "recording"}:
                    voice_bus[start_idx:end_idx] += seg
                else:
                    sfx_bus[start_idx:end_idx] += seg

        duck_env = compute_ducking_envelope(voice_bus)
        music_bus = np.zeros((total_samples, CHANNELS), dtype=np.float32)
        for clip, start_idx, should_duck in music_items:
            end_idx = min(total_samples, start_idx + len(clip))
            seg = clip[: end_idx - start_idx]
            if should_duck:
                seg = seg * duck_env[start_idx:end_idx, None]
            music_bus[start_idx:end_idx] += seg

        mixed = voice_bus + music_bus + sfx_bus
        peak = float(np.max(np.abs(mixed))) if len(mixed) else 0.0
        if peak > 0.98:
            mixed = mixed * (0.98 / peak)

        raw_wav = tmp_path / "mixed_raw.wav"
        write_wav_f32_stereo(mixed, raw_wav)

        if normalize_loudness and exe is not None:
            output_wav.parent.mkdir(parents=True, exist_ok=True)
            cmd = [
                str(exe),
                "-y",
                "-i",
                str(raw_wav),
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                str(CHANNELS),
                "-c:a",
                "pcm_s16le",
                str(output_wav),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0 or not output_wav.is_file():
                write_wav_f32_stereo(mixed, output_wav)
        else:
            write_wav_f32_stereo(mixed, output_wav)

    return output_wav


def mux_audio_with_video(
    video_mp4: Path,
    audio_wav: Path,
    output_mp4: Path,
    ffmpeg_bin: Path | None = None,
    ffprobe_bin: Path | None = None,
) -> Path:
    """Mux a 48 kHz WAV track into an MP4 without re-encoding video and verify sync."""
    exe = ffmpeg_bin or find_ffmpeg_executable("ffmpeg")
    probe = ffprobe_bin or find_ffmpeg_executable("ffprobe")
    if not exe or not probe:
        raise RuntimeError("ffmpeg and ffprobe are required to mux and verify audio.")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(exe),
        "-y",
        "-i",
        str(video_mp4),
        "-i",
        str(audio_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-ar",
        str(SAMPLE_RATE),
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not output_mp4.is_file():
        raise RuntimeError(f"FFmpeg audio mux failed: {proc.stderr[-600:]}")

    verify_audio_video_sync(output_mp4, ffprobe_bin=probe)
    return output_mp4


def verify_audio_video_sync(
    mp4_path: Path,
    max_delta_s: float = 0.15,
    ffprobe_bin: Path | None = None,
) -> dict[str, float]:
    """Verify MP4 contains both video and 48 kHz audio streams within max_delta_s."""
    probe = ffprobe_bin or find_ffmpeg_executable("ffprobe")
    if not probe:
        raise RuntimeError("ffprobe not found.")
    cmd = [
        str(probe),
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,sample_rate,duration",
        "-of",
        "json",
        str(mp4_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {mp4_path}: {proc.stderr[-400:]}")
    streams = json.loads(proc.stdout).get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v_stream or not a_stream:
        raise RuntimeError(f"Missing video or audio stream in {mp4_path}")
    sr = int(a_stream.get("sample_rate", 0))
    if sr != SAMPLE_RATE:
        raise RuntimeError(f"Expected {SAMPLE_RATE} Hz audio stream, got {sr} Hz")
    v_dur = float(v_stream.get("duration", 0.0))
    a_dur = float(a_stream.get("duration", 0.0))
    delta = abs(v_dur - a_dur)
    if delta > max_delta_s:
        raise RuntimeError(
            f"Audio/video duration delta {delta:.3f}s exceeds limit {max_delta_s:.3f}s"
        )
    return {
        "video_duration_s": v_dur,
        "audio_duration_s": a_dur,
        "delta_s": delta,
        "sample_rate": sr,
    }
