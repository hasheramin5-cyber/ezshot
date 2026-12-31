# SPDX-License-Identifier: Apache-2.0
"""Offline voiceover catalog and sherpa-onnx TTS wrapper with honest license tracking.

Engine: `sherpa-onnx` (Apache-2.0, optional extra `uv sync --extra voice`).
Base EzShot never imports `sherpa_onnx` at module import time so core installs stay tiny.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import wave
from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel

from ezshot.paths import find_ffmpeg_executable, find_repo_root
from ezshot.phonemize import hindi_to_ipa, ipa_to_codepoint_sentences, urdu_to_ipa

VoiceBackend = Literal["kokoro", "piper_vits"]

KOKORO_ARCHIVE_URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
    "kokoro-int8-multi-lang-v1_0.tar.bz2"
)
KOKORO_DIR_NAME = "kokoro-int8-multi-lang-v1_0"

URDU_ONNX_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/ur/ur_PK/fasih/medium/"
    "ur_PK-fasih-medium.onnx"
)
URDU_JSON_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/ur/ur_PK/fasih/medium/"
    "ur_PK-fasih-medium.onnx.json"
)
URDU_DIR_NAME = "ur_PK-fasih-medium"

URDU_HONEST_NOTE = (
    "No fully clean commercial-safe offline Urdu TTS voice was verified. "
    "Meta MMS Urdu is CC-BY-NC-4.0. ur_PK-fasih-medium carries an MIT model card, "
    "but its v1 checkpoint was initialized from hi_IN-rohan-medium (IIT Madras Indic TTS, "
    "no resale). Use your own recorded Urdu audio for commercial projects."
)


class VoiceEntry(BaseModel):
    """Metadata and audited license entry for one offline voice."""

    voice_id: str
    language: str
    label: str
    backend: VoiceBackend
    speaker_id: int = 0
    kokoro_lang: str = ""
    license: str
    commercial_safe: bool
    source_url: str
    notes: str = ""


VOICE_CATALOG: dict[str, VoiceEntry] = {
    "en_af_heart": VoiceEntry(
        voice_id="en_af_heart",
        language="en",
        label="English US Female (Kokoro af_heart, Grade A)",
        backend="kokoro",
        speaker_id=3,
        kokoro_lang="en-us",
        license="Apache-2.0",
        commercial_safe=True,
        source_url="https://huggingface.co/hexgrad/Kokoro-82M",
        notes="Uses kokoro-int8-multi-lang-v1_0 via sherpa-onnx (Apache-2.0).",
    ),
    "en_am_michael": VoiceEntry(
        voice_id="en_am_michael",
        language="en",
        label="English US Male (Kokoro am_michael, Grade C+)",
        backend="kokoro",
        speaker_id=16,
        kokoro_lang="en-us",
        license="Apache-2.0",
        commercial_safe=True,
        source_url="https://huggingface.co/hexgrad/Kokoro-82M",
        notes="Uses kokoro-int8-multi-lang-v1_0 via sherpa-onnx (Apache-2.0).",
    ),
    "hi_hf_alpha": VoiceEntry(
        voice_id="hi_hf_alpha",
        language="hi",
        label="Hindi Female (Kokoro hf_alpha)",
        backend="kokoro",
        speaker_id=31,
        kokoro_lang="hi",
        license="Apache-2.0",
        commercial_safe=True,
        source_url="https://huggingface.co/hexgrad/Kokoro-82M",
        notes="Uses Apache-2.0 pure-Python Devanagari-to-IPA via phoneme_codepoints.",
    ),
    "hi_hm_omega": VoiceEntry(
        voice_id="hi_hm_omega",
        language="hi",
        label="Hindi Male (Kokoro hm_omega)",
        backend="kokoro",
        speaker_id=33,
        kokoro_lang="hi",
        license="Apache-2.0",
        commercial_safe=True,
        source_url="https://huggingface.co/hexgrad/Kokoro-82M",
        notes="Uses Apache-2.0 pure-Python Devanagari-to-IPA via phoneme_codepoints.",
    ),
    "ur_fasih_medium": VoiceEntry(
        voice_id="ur_fasih_medium",
        language="ur",
        label="Urdu Male (ur_PK-fasih-medium, NON-COMMERCIAL CAVEAT)",
        backend="piper_vits",
        speaker_id=0,
        license="MIT model card (inherited hi_IN-rohan-medium v1 base caveat)",
        commercial_safe=False,
        source_url="https://huggingface.co/rhasspy/piper-voices/tree/main/ur/ur_PK/fasih/medium",
        notes=URDU_HONEST_NOTE,
    ),
}


def list_voices() -> list[VoiceEntry]:
    """Return all registered offline voices with audited license info."""
    return list(VOICE_CATALOG.values())


def get_voice(voice_id: str) -> VoiceEntry:
    if voice_id not in VOICE_CATALOG:
        known = ", ".join(sorted(VOICE_CATALOG))
        raise ValueError(f"Unknown voice '{voice_id}'. Available: {known}")
    return VOICE_CATALOG[voice_id]


def _default_cache_dir(repo_root: Path | None = None) -> Path:
    root = repo_root or find_repo_root()
    return root / ".ezshot_cache" / "voices"


def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": "EzShot/0.2"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        dest.write_bytes(resp.read())
    return dest


def _encode_varint(n: int) -> bytes:
    out = bytearray()
    while n >= 0x80:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


def _onnx_meta_prop(key: str, value: str) -> bytes:
    kb = key.encode("utf-8")
    vb = value.encode("utf-8")
    entry = b"\x0a" + _encode_varint(len(kb)) + kb + b"\x12" + _encode_varint(len(vb)) + vb
    return b"\x72" + _encode_varint(len(entry)) + entry


def _ensure_sherpa_vits_metadata(src_onnx: Path, patched_onnx: Path, sample_rate: int) -> Path:
    """Append sherpa-onnx metadata_props to a raw Piper ONNX file (pure Python)."""
    if patched_onnx.is_file() and patched_onnx.stat().st_size > src_onnx.stat().st_size:
        return patched_onnx
    shutil.copyfile(src_onnx, patched_onnx)
    with patched_onnx.open("ab") as fh:
        for k, v in (
            ("model_type", "vits"),
            ("comment", "piper"),
            ("language", "Urdu"),
            ("voice", "ur"),
            ("has_espeak", "1"),
            ("n_speakers", "1"),
            ("sample_rate", str(sample_rate)),
        ):
            fh.write(_onnx_meta_prop(k, v))
    return patched_onnx


def _write_piper_tokens_txt(config_json: Path, tokens_txt: Path) -> set[str]:
    """Write single-codepoint tokens.txt required by sherpa-onnx VITS loader."""
    meta = json.loads(config_json.read_text(encoding="utf-8"))
    id_map = meta.get("phoneme_id_map", {})
    valid: set[str] = set()
    lines: list[str] = []
    for sym, ids in sorted(id_map.items(), key=lambda kv: kv[1][0] if kv[1] else 0):
        if len(sym) == 1 and sym != "\n" and ids:
            lines.append(f"{sym} {ids[0]}")
            valid.add(sym)
    tokens_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return valid


def _read_tokens_set(tokens_txt: Path) -> set[str]:
    valid: set[str] = set()
    for line in tokens_txt.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith(" "):
            valid.add(line.split()[0])
    return valid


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


def ensure_urdu_bundle(cache_dir: Path | None = None) -> tuple[Path, Path, set[str]]:
    """Download ur_PK-fasih-medium and prepare sherpa-onnx patched ONNX + tokens.txt."""
    base = cache_dir or _default_cache_dir()
    target = base / URDU_DIR_NAME
    target.mkdir(parents=True, exist_ok=True)
    raw_onnx = target / "ur_PK-fasih-medium.onnx"
    json_path = target / "ur_PK-fasih-medium.onnx.json"
    _download(URDU_ONNX_URL, raw_onnx)
    _download(URDU_JSON_URL, json_path)

    meta = json.loads(json_path.read_text(encoding="utf-8"))
    sr = int(meta.get("audio", {}).get("sample_rate", 22050))
    patched_onnx = _ensure_sherpa_vits_metadata(
        raw_onnx, target / "ur_PK-fasih-medium.sherpa.onnx", sr
    )
    tokens_txt = target / "tokens.txt"
    valid_tokens = _write_piper_tokens_txt(json_path, tokens_txt)
    return patched_onnx, tokens_txt, valid_tokens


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
    voice_id: str,
    output_wav: Path,
    *,
    speed: float = 1.0,
    cache_dir: Path | None = None,
) -> Path:
    """Synthesize text offline via sherpa-onnx and write a 48 kHz WAV."""
    try:
        import sherpa_onnx
    except ImportError as exc:
        raise RuntimeError(
            "Optional voice extra is not installed. Run: `uv sync --dev --extra voice`"
        ) from exc

    entry = get_voice(voice_id)
    base_cache = cache_dir or _default_cache_dir()

    if entry.backend == "kokoro":
        bundle = ensure_kokoro_bundle(base_cache)
        model_file = bundle / "model.int8.onnx"
        if not model_file.is_file():
            model_file = bundle / "model.onnx"
        lex_name = "lexicon-gb-en.txt" if entry.kokoro_lang == "en-gb" else "lexicon-us-en.txt"
        lex_path = str(bundle / lex_name) if (bundle / lex_name).is_file() else ""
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

        if entry.language == "hi":
            valid = _read_tokens_set(bundle / "tokens.txt")
            ipa = hindi_to_ipa(text)
            gcfg = sherpa_onnx.GenerationConfig()
            gcfg.sid = entry.speaker_id
            gcfg.speed = speed
            gcfg.phoneme_codepoints = ipa_to_codepoint_sentences(ipa, valid)
            audio = tts.generate("", config=gcfg)
        else:
            audio = tts.generate(text, sid=entry.speaker_id, speed=speed)
    else:
        patched_onnx, tokens_txt, valid_tokens = ensure_urdu_bundle(base_cache)
        vits_cfg = sherpa_onnx.OfflineTtsVitsModelConfig(
            model=str(patched_onnx),
            tokens=str(tokens_txt),
            noise_scale=0.667,
            noise_scale_w=0.8,
            length_scale=1.0,
        )
        tts_cfg = sherpa_onnx.OfflineTtsConfig(
            model=sherpa_onnx.OfflineTtsModelConfig(vits=vits_cfg, num_threads=4)
        )
        tts = sherpa_onnx.OfflineTts(tts_cfg)
        ipa = urdu_to_ipa(text)
        gcfg = sherpa_onnx.GenerationConfig()
        gcfg.sid = entry.speaker_id
        gcfg.speed = speed
        gcfg.phoneme_codepoints = ipa_to_codepoint_sentences(ipa, valid_tokens)
        audio = tts.generate("", config=gcfg)

    if not audio.samples:
        raise RuntimeError(f"TTS returned empty audio for voice '{voice_id}'.")

    with tempfile.TemporaryDirectory(prefix="ezshot_tts_") as tmp_dir:
        raw_wav = Path(tmp_dir) / "raw.wav"
        _write_pcm16_wav(np.asarray(audio.samples), int(audio.sample_rate), raw_wav)
        _resample_to_48k_mono(raw_wav, output_wav)
    return output_wav
