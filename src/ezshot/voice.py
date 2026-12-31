# SPDX-License-Identifier: Apache-2.0
"""English-only offline voiceover using Kokoro-82M via sherpa-onnx (Apache-2.0).

Base EzShot never imports `sherpa_onnx` at module import time so core installs stay small.
Install the optional extra with: `uv sync --dev --extra voice`.
"""

from __future__ import annotations

import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import wave
from pathlib import Path

import numpy as np
from pydantic import BaseModel

from ezshot.paths import find_ffmpeg_executable, find_repo_root

KOKORO_ARCHIVE_URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
    "kokoro-int8-multi-lang-v1_0.tar.bz2"
)
KOKORO_DIR_NAME = "kokoro-int8-multi-lang-v1_0"
DEFAULT_VOICE_ID = "en_af_heart"


class VoiceEntry(BaseModel):
    """Metadata and audited license entry for the supported English voice."""

    voice_id: str
    language: str
    label: str
    speaker_id: int
    license: str
    commercial_safe: bool
    source_url: str
    notes: str = ""


VOICE_CATALOG: dict[str, VoiceEntry] = {
    DEFAULT_VOICE_ID: VoiceEntry(
        voice_id=DEFAULT_VOICE_ID,
        language="en",
        label="English US Female (Kokoro af_heart, Grade A)",
        speaker_id=3,
        license="Apache-2.0",
        commercial_safe=True,
        source_url="https://huggingface.co/hexgrad/Kokoro-82M",
        notes="Natural Grade A English voice via kokoro-int8-multi-lang-v1_0 and sherpa-onnx.",
    ),
}


def list_voices() -> list[VoiceEntry]:
    """Return the supported English voice list with license details."""
    return list(VOICE_CATALOG.values())


def get_voice(voice_id: str = DEFAULT_VOICE_ID) -> VoiceEntry:
    if voice_id not in VOICE_CATALOG:
        known = ", ".join(sorted(VOICE_CATALOG))
        raise ValueError(f"Unknown voice '{voice_id}'. Supported English voice: {known}")
    return VOICE_CATALOG[voice_id]


def _default_cache_dir(repo_root: Path | None = None) -> Path:
    root = repo_root or find_repo_root()
    return root / ".ezshot_cache" / "voices"


def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": "EzShot/0.3"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        dest.write_bytes(resp.read())
    return dest


def ensure_kokoro_bundle(cache_dir: Path | None = None) -> Path:
    """Download and extract kokoro-int8-multi-lang-v1_0 if missing."""
    base = cache_dir or _default_cache_dir()
    target = base / KOKORO_DIR_NAME
    if (target / "model.int8.onnx").is_file() and (target / "voices.bin").is_file():
        return target
    base.mkdir(parents=True, exist_ok=True)
    archive = base / f"{KOKORO_DIR_NAME}.tar.bz2"
    _download(KOKORO_ARCHIVE_URL, archive)
    with tarfile.open(archive, mode="r:bz2") as tf:
        tf.extractall(base, filter="data")
    archive.unlink(missing_ok=True)
    return target


def _write_pcm16_wav(samples: np.ndarray, sample_rate: int, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(samples, dtype=np.float32)
    pcm = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(dest), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    return dest


def _resample_to_48k_mono(src_wav: Path, dest_wav: Path) -> Path:
    ffmpeg = find_ffmpeg_executable("ffmpeg")
    if not ffmpeg:
        shutil.copyfile(src_wav, dest_wav)
        return dest_wav
    dest_wav.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(src_wav),
            "-ac",
            "1",
            "-ar",
            "48000",
            "-c:a",
            "pcm_s16le",
            str(dest_wav),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not dest_wav.is_file():
        raise RuntimeError(f"FFmpeg resample failed: {proc.stderr[-400:]}")
    return dest_wav


def synthesize_speech(
    text: str,
    voice_id: str = DEFAULT_VOICE_ID,
    output_wav: Path = ...,  # type: ignore[assignment]
    *,
    speed: float = 1.0,
    cache_dir: Path | None = None,
) -> Path:
    """Synthesize English text offline via sherpa-onnx and write a 48 kHz mono WAV."""
    try:
        import sherpa_onnx
    except ImportError as exc:
        raise RuntimeError(
            "Optional voice extra is not installed. Run: `uv sync --dev --extra voice`"
        ) from exc

    entry = get_voice(voice_id)
    bundle = ensure_kokoro_bundle(cache_dir or _default_cache_dir())
    model_file = bundle / "model.int8.onnx"
    if not model_file.is_file():
        model_file = bundle / "model.onnx"
    lex_path = str(bundle / "lexicon-us-en.txt") if (bundle / "lexicon-us-en.txt").is_file() else ""
    kokoro_cfg = sherpa_onnx.OfflineTtsKokoroModelConfig(
        model=str(model_file),
        voices=str(bundle / "voices.bin"),
        tokens=str(bundle / "tokens.txt"),
        lexicon=lex_path,
    )
    tts_cfg = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(kokoro=kokoro_cfg, num_threads=4)
    )
    tts = sherpa_onnx.OfflineTts(tts_cfg)
    audio = tts.generate(text, sid=entry.speaker_id, speed=speed)
    if not audio.samples:
        raise RuntimeError(f"TTS returned empty audio for voice '{voice_id}'.")

    with tempfile.TemporaryDirectory(prefix="ezshot_tts_") as tmp_dir:
        raw_wav = Path(tmp_dir) / "raw.wav"
        _write_pcm16_wav(np.asarray(audio.samples), int(audio.sample_rate), raw_wav)
        _resample_to_48k_mono(raw_wav, output_wav)
    return output_wav
