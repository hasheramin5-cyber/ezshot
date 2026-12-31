# SPDX-License-Identifier: Apache-2.0
"""Crisp 2D text and PNG logo overlay compositor using Pillow and FFmpeg."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ezshot.paths import find_ffmpeg_executable
from ezshot.scene import OverlayPosition, TextOverlaySpec


def _hex_to_rgba(color_hex: str, alpha: int = 255) -> tuple[int, int, int, int]:
    cleaned = color_hex.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6:
        return (255, 255, 255, alpha)
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16), alpha)


def _load_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=font_size)
            except OSError:
                continue
    return ImageFont.load_default()


def _compute_xy(
    canvas_w: int,
    canvas_h: int,
    item_w: int,
    item_h: int,
    position: OverlayPosition,
    margin_px: int,
) -> tuple[int, int]:
    if position == "center":
        return ((canvas_w - item_w) // 2, (canvas_h - item_h) // 2)
    if position == "top":
        return ((canvas_w - item_w) // 2, margin_px)
    if position == "bottom":
        return ((canvas_w - item_w) // 2, canvas_h - item_h - margin_px)
    if position == "top_left":
        return (margin_px, margin_px)
    if position == "bottom_left":
        return (margin_px, canvas_h - item_h - margin_px)
    return (canvas_w - item_w - margin_px, canvas_h - item_h - margin_px)


def _scale_alpha(alpha_factor: float) -> float:
    return max(0.0, min(1.0, alpha_factor))


def compute_overlay_alpha(spec: TextOverlaySpec, at_seconds: float) -> float:
    """Return overlay visibility factor in [0.0, 1.0] at timestamp at_seconds."""
    if at_seconds < spec.start_s or at_seconds > spec.end_s:
        return 0.0
    factor = 1.0
    if spec.fade_in_s > 0.0:
        factor = min(factor, (at_seconds - spec.start_s) / spec.fade_in_s)
    if spec.fade_out_s > 0.0:
        factor = min(factor, (spec.end_s - at_seconds) / spec.fade_out_s)
    return _scale_alpha(factor)


def render_overlay_layer(
    spec: TextOverlaySpec,
    width: int,
    height: int,
    alpha_factor: float = 1.0,
) -> Image.Image:
    """Render one overlay onto a transparent RGBA canvas at (width, height)."""
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    if alpha_factor <= 0.0:
        return canvas

    # Scale font and margins proportionally relative to 1280px reference width.
    scale = max(0.35, width / 1280.0)
    margin = round(spec.margin_px * scale)
    pad = round(spec.padding_px * scale)

    if spec.image_path and Path(spec.image_path).is_file():
        logo = Image.open(spec.image_path).convert("RGBA")
        max_w = max(32, round(width * 0.28))
        if logo.width > max_w:
            ratio = max_w / float(logo.width)
            logo = logo.resize(
                (max_w, max(1, round(logo.height * ratio))), Image.Resampling.LANCZOS
            )
        x, y = _compute_xy(width, height, logo.width, logo.height, spec.position, margin)
        canvas.alpha_composite(logo, (x, y))
    elif spec.text:
        draw = ImageDraw.Draw(canvas)
        font = _load_font(max(12, round(spec.font_size * scale)))
        bbox = draw.multiline_textbbox((0, 0), spec.text, font=font, align="center", spacing=6)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        box_w = text_w + pad * 2
        box_h = text_h + pad * 2
        x, y = _compute_xy(width, height, box_w, box_h, spec.position, margin)
        if spec.bg_color:
            bg_rgba = _hex_to_rgba(spec.bg_color, alpha=210)
            draw.rectangle((x, y, x + box_w, y + box_h), fill=bg_rgba)
        fg_rgba = _hex_to_rgba(spec.color, alpha=255)
        draw.multiline_text(
            (x + pad - bbox[0], y + pad - bbox[1]),
            spec.text,
            font=font,
            fill=fg_rgba,
            align="center",
            spacing=6,
        )

    if alpha_factor < 0.999:
        r, g, b, a = canvas.split()
        a = a.point(lambda val: round(val * alpha_factor))
        canvas = Image.merge("RGBA", (r, g, b, a))
    return canvas


def apply_overlays_to_image(
    image_path: Path,
    overlays: list[TextOverlaySpec],
    at_seconds: float,
) -> Path:
    """Composite active 2D overlays directly onto a rendered still PNG."""
    if not overlays:
        return image_path
    active = [(ov, compute_overlay_alpha(ov, at_seconds)) for ov in overlays]
    active = [(ov, a) for ov, a in active if a > 0.0]
    if not active:
        return image_path

    base = Image.open(image_path).convert("RGBA")
    for ov, alpha in active:
        layer = render_overlay_layer(ov, base.width, base.height, alpha_factor=alpha)
        base = Image.alpha_composite(base, layer)
    base.convert("RGB").save(image_path, format="PNG")
    return image_path


def apply_overlays_to_video(
    input_mp4: Path,
    output_mp4: Path,
    overlays: list[TextOverlaySpec],
    width: int,
    height: int,
    ffmpeg_bin: Path | None = None,
) -> Path:
    """Composite timed 2D RGBA PNG overlays onto an MP4 video via FFmpeg."""
    if not overlays:
        if input_mp4 != output_mp4:
            output_mp4.write_bytes(input_mp4.read_bytes())
        return output_mp4

    exe = ffmpeg_bin or find_ffmpeg_executable("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg not found. Cannot composite 2D overlays.")

    with tempfile.TemporaryDirectory(prefix="ezshot_ov_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        inputs: list[str] = ["-i", str(input_mp4)]
        filter_parts: list[str] = []
        last_label = "[0:v]"

        for idx, ov in enumerate(overlays, start=1):
            layer_png = tmp_path / f"overlay_{idx}.png"
            layer = render_overlay_layer(ov, width, height, alpha_factor=1.0)
            layer.save(layer_png, format="PNG")
            inputs.extend(["-loop", "1", "-i", str(layer_png)])

            ov_label = f"[ov{idx}]"
            fade_ops: list[str] = ["format=rgba"]
            if ov.fade_in_s > 0.0:
                fade_ops.append(f"fade=t=in:st={ov.start_s:.3f}:d={ov.fade_in_s:.3f}:alpha=1")
            if ov.fade_out_s > 0.0:
                fade_start = max(ov.start_s, ov.end_s - ov.fade_out_s)
                fade_ops.append(f"fade=t=out:st={fade_start:.3f}:d={ov.fade_out_s:.3f}:alpha=1")
            filter_parts.append(f"[{idx}:v]{','.join(fade_ops)}{ov_label}")

            out_label = f"[v{idx}]"
            filter_parts.append(
                f"{last_label}{ov_label}overlay=0:0:shortest=1:"
                f"enable='between(t,{ov.start_s:.3f},{ov.end_s:.3f})'{out_label}"
            )
            last_label = out_label

        cmd = [
            str(exe),
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            last_label,
            "-map",
            "0:a?",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not output_mp4.is_file():
            tail = (proc.stderr or proc.stdout or "")[-800:]
            raise RuntimeError(f"FFmpeg overlay composite failed (exit {proc.returncode}):\n{tail}")
    return output_mp4
