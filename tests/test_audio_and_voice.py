# SPDX-License-Identifier: Apache-2.0
"""Tests for 48 kHz audio mixing, auto-ducking, mux verification, and voice licenses."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import pytest

from ezshot.audio import (
    SAMPLE_RATE,
    compute_ducking_envelope,
    mix_audio_tracks,
    mux_audio_with_video,
    read_wav_f32_stereo,
    verify_audio_video_sync,
    write_wav_f32_stereo,
)
from ezshot.paths import find_ffmpeg_executable
from ezshot.phonemize import hindi_to_ipa, ipa_to_codepoint_sentences, urdu_to_ipa
from ezshot.scene import AudioTrackSpec
from ezshot.voice import get_voice, list_voices


def test_phonemizers_convert_hindi_and_urdu_to_ipa() -> None:
    hi = hindi_to_ipa("नमस्ते। अपनी फिल्म बनाएं।")
    assert "nəməst" in hi
    assert "." in hi

    ur = urdu_to_ipa("خوش آمدید۔ اپنی فلم سادہ الفاظ میں بیان کریں۔")
    assert "xuʃ" in ur
    assert "fɪlm" in ur

    sents = ipa_to_codepoint_sentences(
        "xuʃ aːmədiːd. fɪlm.", {"x", "u", "ʃ", "a", "ː", "m", "ə", "d", "i", "f", "ɪ", "l", "."}
    )
    assert len(sents) == 2


def _sine_wav(path: Path, freq_hz: float, duration_s: float, amp: float = 0.4) -> Path:
    t = np.arange(round(duration_s * SAMPLE_RATE), dtype=np.float32) / float(SAMPLE_RATE)
    wave_data = (amp * np.sin(2.0 * np.pi * freq_hz * t)).astype(np.float32)
    stereo = np.stack([wave_data, wave_data], axis=1)
    return write_wav_f32_stereo(stereo, path)


def test_voice_catalog_audits_licenses_and_urdu_caveat() -> None:
    voices = list_voices()
    langs = {v.language for v in voices}
    assert {"en", "hi", "ur"}.issubset(langs)

    assert get_voice("en_af_heart").commercial_safe is True
    assert get_voice("en_af_heart").license == "Apache-2.0"
    assert get_voice("hi_hf_alpha").commercial_safe is True

    urdu = get_voice("ur_fasih_medium")
    assert urdu.commercial_safe is False
    assert "hi_IN-rohan-medium" in urdu.notes


def test_music_ducking_reduces_level_during_voice() -> None:
    total = SAMPLE_RATE * 2
    voice_bus = np.zeros((total, 2), dtype=np.float32)
    # Active voice between 0.5s and 1.5s.
    t = np.arange(SAMPLE_RATE, dtype=np.float32) / float(SAMPLE_RATE)
    tone = 0.35 * np.sin(2.0 * np.pi * 220.0 * t)
    voice_bus[SAMPLE_RATE // 2 : SAMPLE_RATE + SAMPLE_RATE // 2, 0] = tone
    voice_bus[SAMPLE_RATE // 2 : SAMPLE_RATE + SAMPLE_RATE // 2, 1] = tone

    env = compute_ducking_envelope(voice_bus, duck_db=-10.0)
    quiet_gain = float(np.mean(env[: SAMPLE_RATE // 4]))
    ducked_gain = float(np.mean(env[int(0.8 * SAMPLE_RATE) : int(1.3 * SAMPLE_RATE)]))
    assert quiet_gain > 0.95
    assert ducked_gain < 0.40


def test_mix_and_mux_48k_sync_with_ffmpeg(tmp_path: Path) -> None:
    ffmpeg = find_ffmpeg_executable("ffmpeg")
    ffprobe = find_ffmpeg_executable("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("ffmpeg/ffprobe not installed on this runner")

    voice_wav = _sine_wav(tmp_path / "voice.wav", 440.0, 0.8, amp=0.5)
    music_wav = _sine_wav(tmp_path / "music.wav", 180.0, 1.0, amp=0.25)
    sfx_wav = _sine_wav(tmp_path / "sfx.wav", 880.0, 0.2, amp=0.35)

    tracks = [
        AudioTrackSpec(
            id="music",
            kind="music",
            start_s=0.0,
            gain_db=-3.0,
            duck_under_voice=True,
            loop_to_duration=True,
            file_path=str(music_wav),
        ),
        AudioTrackSpec(
            id="vo",
            kind="recording",
            start_s=0.6,
            file_path=str(voice_wav),
        ),
        AudioTrackSpec(
            id="chime",
            kind="sfx",
            start_s=0.1,
            file_path=str(sfx_wav),
        ),
    ]
    master_wav = tmp_path / "master.wav"
    mix_audio_tracks(tracks, duration_seconds=2.0, output_wav=master_wav, ffmpeg_bin=ffmpeg)
    mixed = read_wav_f32_stereo(master_wav)
    assert mixed.shape[0] >= int(1.95 * SAMPLE_RATE)

    raw_mp4 = tmp_path / "raw_video.mp4"
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=320x180:r=10:d=2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(raw_mp4),
        ],
        check=True,
        capture_output=True,
    )
    out_mp4 = tmp_path / "muxed.mp4"
    mux_audio_with_video(raw_mp4, master_wav, out_mp4, ffmpeg_bin=ffmpeg, ffprobe_bin=ffprobe)
    sync = verify_audio_video_sync(out_mp4, max_delta_s=0.15, ffprobe_bin=ffprobe)
    assert sync["sample_rate"] == SAMPLE_RATE
    assert sync["delta_s"] <= 0.15
