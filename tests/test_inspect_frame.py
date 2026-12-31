# SPDX-License-Identifier: Apache-2.0
"""Tests for automated frame visual QA checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from ezshot.inspect_frame import inspect_frame


def _save_array(arr: np.ndarray, path: Path) -> Path:
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path)
    return path


def test_inspect_frame_fails_pitch_black(tmp_path: Path) -> None:
    img = _save_array(np.zeros((64, 64, 3), dtype=np.uint8), tmp_path / "black.png")
    report = inspect_frame(img)
    assert report.passed is False
    assert any("black" in w.lower() for w in report.warnings)


def test_inspect_frame_fails_blown_out_white(tmp_path: Path) -> None:
    img = _save_array(np.full((64, 64, 3), 255, dtype=np.uint8), tmp_path / "white.png")
    report = inspect_frame(img)
    assert report.passed is False
    assert any("blown out" in w.lower() for w in report.warnings)


def test_inspect_frame_passes_balanced_warm_image(tmp_path: Path) -> None:
    arr = np.zeros((128, 128, 3), dtype=np.uint8)
    for y in range(128):
        for x in range(128):
            checker = 35 if ((x // 8) + (y // 8)) % 2 == 0 else -25
            arr[y, x] = [145 + checker, 105 + checker, 72 + checker]
    img = _save_array(arr, tmp_path / "warm.png")
    report = inspect_frame(img)
    assert report.passed is True
    assert report.warmth_ratio > 1.2
    assert report.sharpness_score > 10.0
