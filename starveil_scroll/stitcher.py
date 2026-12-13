"""Pixel-locked overlap control builder & bottom-gutter-gated seamless mobile webtoon stitcher."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np
from PIL import Image

GutterStyle = Literal["white", "dark", "grad"]


@dataclass
class SeamReport:
    seam_index: int
    prev_bottom_gutter_ratio: float
    next_top_gutter_ratio: float
    mode: str  # "pixel_locked_overlap" | "gated_gutter_breather"
    seam_y: int


def _resolve_gutter_rgb(img: Image.Image, gutter: GutterStyle, region: Literal["bottom", "top"] = "bottom") -> tuple[int, int, int]:
    if gutter == "white":
        return (255, 255, 255)
    if gutter == "dark":
        return (5, 5, 8)
    arr = np.asarray(img.convert("RGB"))
    h = arr.shape[0]
    strip = arr[max(0, h - 24) : max(1, h - 4)] if region == "bottom" else arr[4 : min(h, 24)]
    med = np.median(strip, axis=(0, 1)).astype(int)
    return (int(med[0]), int(med[1]), int(med[2]))


def make_overlap_ctrl(prev_im: Image.Image, gutter: GutterStyle = "white", overlap_ratio: float = 0.25) -> Image.Image:
    """Create ctrl_2: top `overlap_ratio` pixel-locked crop of `prev_im` pasted onto a clean gutter canvas."""
    prev_rgb = prev_im.convert("RGB")
    w, h = prev_rgb.size
    ov = max(16, int(round(h * overlap_ratio)))
    bg = _resolve_gutter_rgb(prev_rgb, gutter, region="bottom")
    canvas = Image.new("RGB", (w, h), bg)
    canvas.paste(prev_rgb.crop((0, h - ov, w, h)), (0, 0))
    return canvas


def bottom_gutter_ratio(img: Image.Image, gutter: GutterStyle = "white", band_ratio: float = 0.25) -> float:
    """Estimate fraction of clean breathing gutter pixels in the bottom `band_ratio` of a screen."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    h = arr.shape[0]
    band = arr[int(h * (1.0 - band_ratio)) :]
    if gutter == "white":
        mask = np.all(band >= 242.0, axis=-1)
    elif gutter == "dark":
        mask = np.all(band <= 18.0, axis=-1)
    else:
        bg = np.array(_resolve_gutter_rgb(img, "grad", region="bottom"), dtype=np.float32)
        mask = np.linalg.norm(band - bg, axis=-1) <= 22.0
    return float(mask.mean())


def top_gutter_ratio(img: Image.Image, gutter: GutterStyle = "white", band_ratio: float = 0.18) -> float:
    """Estimate fraction of clean breathing gutter pixels in the top `band_ratio` of a screen."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    h = arr.shape[0]
    band = arr[: max(1, int(h * band_ratio))]
    if gutter == "white":
        mask = np.all(band >= 242.0, axis=-1)
    elif gutter == "dark":
        mask = np.all(band <= 18.0, axis=-1)
    else:
        bg = np.array(_resolve_gutter_rgb(img, "grad", region="top"), dtype=np.float32)
        mask = np.linalg.norm(band - bg, axis=-1) <= 22.0
    return float(mask.mean())


def _overlap_l1_mismatch(prev_arr: np.ndarray, next_arr: np.ndarray, ov: int) -> float:
    """Mean per-pixel RGB difference (0..255) between prev bottom `ov` and next top `ov`."""
    diff = np.abs(prev_arr[-ov:] - next_arr[:ov])
    return float(diff.mean())


def stitch_scroll(
    screens: list[Image.Image],
    gutter: GutterStyle = "white",
    overlap_ratio: float = 0.25,
    auto_gate: bool = True,
    gutter_threshold: float = 0.15,
    mismatch_threshold: float = 42.0,
    breather_px: int = 112,
    feather_px: int = 64,
) -> tuple[Image.Image, list[Image.Image], list[SeamReport]]:
    """Stitch N consecutive webtoon screens into a single mobile vertical scroll.

    Bottom-Gutter Gating (enabled via `auto_gate=True`):
      - When Screen i ends with clean breathing space OR Screen i+1 locks the overlap pixels tightly
        (low L1 mismatch), performs pixel-locked overlap blending with `feather_px` linear feathering.
      - When Screen i ends on a dense full-bleed panel (`bottom_gutter_ratio < gutter_threshold`) AND
        Screen i+1 opens with a clean gutter or high L1 mismatch (`> mismatch_threshold`), automatically
        switches to 0% overlap + a clean `breather_px` gutter band to prevent cross-panel ghosting.
    """
    if not screens:
        raise ValueError("screens must contain at least one PIL.Image")
    if len(screens) == 1:
        return screens[0].convert("RGB"), [], []

    w, h = screens[0].size
    ov = max(16, int(round(h * overlap_ratio)))
    resized = [im.convert("RGB").resize((w, h), Image.Resampling.LANCZOS) for im in screens]
    arrs = [np.asarray(im, dtype=np.float32) for im in resized]

    canvas = arrs[0].copy()
    seam_reports: list[SeamReport] = []
    seam_ys: list[int] = []

    b_len = min(feather_px, ov // 2)
    alpha = np.linspace(0.0, 1.0, b_len, dtype=np.float32)[:, None, None]

    for idx in range(1, len(resized)):
        prev_im, next_im = resized[idx - 1], resized[idx]
        prev_arr, next_arr = arrs[idx - 1], arrs[idx]

        prev_bg_r = bottom_gutter_ratio(prev_im, gutter=gutter, band_ratio=overlap_ratio)
        next_bg_r = top_gutter_ratio(next_im, gutter=gutter, band_ratio=0.18)
        l1_err = _overlap_l1_mismatch(prev_arr, next_arr, ov)

        use_gate = auto_gate and (
            (prev_bg_r < gutter_threshold and next_bg_r >= 0.45)
            or (prev_bg_r < gutter_threshold and l1_err > mismatch_threshold)
            or (l1_err > mismatch_threshold * 1.45)
        )

        if use_gate:
            bg = np.array(_resolve_gutter_rgb(prev_im, gutter, region="bottom"), dtype=np.float32)
            breather = np.broadcast_to(bg[None, None, :], (breather_px, w, 3)).copy()
            seam_y = canvas.shape[0] + breather_px // 2
            canvas = np.concatenate([canvas, breather, next_arr], axis=0)
            mode = "gated_gutter_breather"
        else:
            seam_y = canvas.shape[0]
            tail = next_arr[ov:]
            out = np.concatenate([canvas, tail], axis=0)
            out[seam_y - b_len : seam_y] = (
                out[seam_y - b_len : seam_y] * (1.0 - alpha)
                + next_arr[ov - b_len : ov] * alpha
            )
            canvas = out
            mode = "pixel_locked_overlap"

        seam_ys.append(seam_y)
        seam_reports.append(
            SeamReport(
                seam_index=idx,
                prev_bottom_gutter_ratio=round(prev_bg_r, 3),
                next_top_gutter_ratio=round(next_bg_r, 3),
                mode=mode,
                seam_y=seam_y,
            )
        )

    scroll = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    total_h = scroll.size[1]
    zooms = [scroll.crop((0, max(0, ys - 380), w, min(total_h, ys + 380))) for ys in seam_ys]
    return scroll, zooms, seam_reports
