"""StarVeil-Scroll V4 — Dual-Engine Continuous Vertical Mobile Webtoon LoRA Pipeline."""

from .stitcher import SeamReport, make_overlap_ctrl, bottom_gutter_ratio, top_gutter_ratio, stitch_scroll
from .prompts import PRESETS, build_v4a_prompt, build_v4b_prompt

DEFAULT_HF_REPO = "gdfsdjj145/StarVeil-Scroll-V4"


def __getattr__(name: str):
    if name == "StarVeilScrollEngine":
        from .engine import StarVeilScrollEngine

        return StarVeilScrollEngine
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "StarVeilScrollEngine",
    "DEFAULT_HF_REPO",
    "SeamReport",
    "make_overlap_ctrl",
    "bottom_gutter_ratio",
    "top_gutter_ratio",
    "stitch_scroll",
    "PRESETS",
    "build_v4a_prompt",
    "build_v4b_prompt",
]
