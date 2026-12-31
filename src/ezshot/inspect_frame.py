# SPDX-License-Identifier: Apache-2.0
"""Automated visual QA checks for rendered PNG frames."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import BaseModel, Field


class FrameQAReport(BaseModel):
    """Quantitative sanity metrics for a single rendered frame."""

    path: str
    width: int
    height: int
    file_size_bytes: int
    mean_luma: float
    p01_luma: float
    p50_luma: float
    p99_luma: float
    crushed_black_pct: float
    clipped_white_pct: float
    sharpness_score: float
    warmth_ratio: float
    warnings: list[str] = Field(default_factory=list)
    passed: bool


def _laplacian_variance(luma: np.ndarray) -> float:
    """Compute variance of a simple 4-neighbor discrete Laplacian."""
    if luma.shape[0] < 3 or luma.shape[1] < 3:
        return 0.0
    lap = (
        luma[:-2, 1:-1] + luma[2:, 1:-1] + luma[1:-1, :-2] + luma[1:-1, 2:] - 4.0 * luma[1:-1, 1:-1]
    )
    return float(np.var(lap))


def inspect_frame(image_path: Path) -> FrameQAReport:
    """Analyze a rendered image for blank frames, clipping, sharpness, and warmth."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Frame not found: {image_path}")

    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        width, height = rgb.size
        arr = np.asarray(rgb, dtype=np.float32) / 255.0

    file_size = image_path.stat().st_size
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]

    mean_luma = float(np.mean(luma))
    p01, p50, p99 = (float(v) for v in np.percentile(luma, [1, 50, 99]))
    crushed_pct = float(np.mean(luma < 0.01) * 100.0)
    clipped_pct = float(np.mean(luma > 0.99) * 100.0)
    sharpness = _laplacian_variance(luma * 255.0)

    mean_r = float(np.mean(arr[:, :, 0]))
    mean_b = float(np.mean(arr[:, :, 2]))
    warmth_ratio = mean_r / max(mean_b, 1e-4)

    warnings: list[str] = []
    passed = True

    if mean_luma < 0.02:
        warnings.append("Frame is nearly pitch black (mean luma < 0.02).")
        passed = False
    if mean_luma > 0.97:
        warnings.append("Frame is severely blown out (mean luma > 0.97).")
        passed = False
    if crushed_pct > 45.0:
        warnings.append(f"High crushed blacks: {crushed_pct:.1f}% of pixels below 1% luma.")
    if clipped_pct > 10.0:
        warnings.append(f"High highlight clipping: {clipped_pct:.1f}% of pixels above 99% luma.")
    if sharpness < 1.5:
        warnings.append(f"Very soft or flat frame (sharpness score {sharpness:.2f}).")

    return FrameQAReport(
        path=str(image_path),
        width=width,
        height=height,
        file_size_bytes=file_size,
        mean_luma=round(mean_luma, 4),
        p01_luma=round(p01, 4),
        p50_luma=round(p50, 4),
        p99_luma=round(p99, 4),
        crushed_black_pct=round(crushed_pct, 2),
        clipped_white_pct=round(clipped_pct, 2),
        sharpness_score=round(sharpness, 2),
        warmth_ratio=round(warmth_ratio, 3),
        warnings=warnings,
        passed=passed,
    )
