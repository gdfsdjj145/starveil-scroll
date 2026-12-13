#!/usr/bin/env python3
"""Interactive Gradio Studio for StarVeil-Scroll V4 (Native 1:2.6 + Continuous 1->2->3 Mobile Webtoon)."""

from __future__ import annotations

import os
import gradio as gr
from PIL import Image

from starveil_scroll import (
    DEFAULT_HF_REPO,
    StarVeilScrollEngine,
    build_v4a_prompt,
    build_v4b_prompt,
    stitch_scroll,
)

ENGINE = StarVeilScrollEngine(
    v4a_lora=os.environ.get("STARVEIL_V4A_LORA") or None,
    v4b_lora=os.environ.get("STARVEIL_V4B_LORA") or None,
    hf_repo=os.environ.get("STARVEIL_HF_REPO", DEFAULT_HF_REPO),
    precision=os.environ.get("STARVEIL_PRECISION", "fp8_lora_bf16"),  # type: ignore[arg-type]
)


def run_tall(desc: str, gutter: str, textless: bool, seed: int, steps: int):
    prompt = desc if "sv_webtoon_scroll" in desc else build_v4a_prompt(desc, gutter=gutter, tall_2screen=True, textless=textless)
    img = ENGINE.generate_tall_2screen(prompt=prompt, seed=int(seed), steps=int(steps), has_zh=not textless)
    return img, prompt


def run_chain(p1: str, p2: str, p3: str, gutter: str, overlap: float, auto_gate: bool, textless: bool, seed: int, steps: int):
    raw = [p for p in [p1, p2, p3] if p and p.strip()]
    if not raw:
        raise gr.Error("Please enter at least Screen 1 prompt.")
    formatted = []
    for idx, p in enumerate(raw):
        if idx == 0:
            formatted.append(p if "sv_webtoon_scroll" in p else build_v4a_prompt(p, gutter=gutter, beat="start", textless=textless))
        else:
            beat = "climax" if idx == len(raw) - 1 else "mid"
            formatted.append(p if "sv_scroll_continue" in p else build_v4b_prompt(p, gutter=gutter, beat=beat, breakout=(beat == "climax"), textless=textless))
    screens, scroll, _, reports = ENGINE.generate_chain(
        prompts=formatted,
        gutter=gutter,  # type: ignore[arg-type]
        overlap_ratio=float(overlap),
        seed=int(seed),
        steps=int(steps),
        has_zh=not textless,
        auto_gate=auto_gate,
    )
    summary = "\n".join(
        f"Seam {r.seam_index}->{r.seam_index+1}: {r.mode} (bottom_gutter={r.prev_bottom_gutter_ratio:.2f})"
        for r in reports
    ) or "Single screen generated."
    return scroll, screens, summary


def run_continue(prev_img: Image.Image, desc: str, gutter: str, overlap: float, auto_gate: bool, textless: bool, seed: int, steps: int):
    if prev_img is None:
        raise gr.Error("Upload Screen 1 first.")
    prev_rgb = prev_img.convert("RGB").resize((768, 1344), Image.Resampling.LANCZOS)
    prompt = desc if "sv_scroll_continue" in desc else build_v4b_prompt(desc, gutter=gutter, beat="mid", textless=textless)
    s2 = ENGINE.continue_next_screen(
        prev_screen=prev_rgb,
        prompt=prompt,
        gutter=gutter,  # type: ignore[arg-type]
        overlap_ratio=float(overlap),
        seed=int(seed),
        steps=int(steps),
        lora_scale=1.0,
    )
    scroll, _, reports = stitch_scroll([prev_rgb, s2], gutter=gutter, overlap_ratio=float(overlap), auto_gate=auto_gate)  # type: ignore[arg-type]
    return s2, scroll, f"Seam 1->2: {reports[0].mode} (bottom_gutter={reports[0].prev_bottom_gutter_ratio:.2f})"


with gr.Blocks(title="StarVeil-Scroll V4 — Continuous Mobile Webtoon Studio") as demo:
    gr.Markdown(
        "# StarVeil-Scroll V4 — Dual-Engine Continuous Mobile Webtoon Studio\n"
        "Open-source `Qwen-Image` (V4-A) + `Qwen-Image-Edit-2509` Dual-Control (V4-B) mobile webtoon scroll generator.\n\n"
        "> **No 24–40GB GPU?** Try 1-click cloud generation, OC identity lock & multi-episode publishing at **[StarVeil AI](https://starveilai.com)**."
    )

    with gr.Tab("1. Native 1:2.6 Ultra-Tall Strip (V4-A)"):
        t_desc = gr.Textbox(
            label="Scene Description (2-screen vertical rhythm)",
            lines=4,
            value='two-screen tall vertical serialized Korean romance webtoon scroll on pure white gutter: upper slanted cafe window panel of a brown-haired boy handing a warm scarf to a surprised girl with snow breaking right border, pure white middle gutter with staggered bubbles "外面下雪了。" and "谢谢你……", leading into lower slanted close-up panel of her blushing smile holding the scarf',
        )
        with gr.Row():
            t_gutter = gr.Radio(["white", "dark", "grad"], value="white", label="Gutter")
            t_textless = gr.Checkbox(value=False, label="Textless (No Bubbles)")
            t_seed = gr.Number(value=4001, precision=0, label="Seed")
            t_steps = gr.Slider(16, 40, value=28, step=1, label="Steps")
        t_btn = gr.Button("Generate 640×1664 Scroll", variant="primary")
        t_out = gr.Image(label="Native 1:2.6 Scroll", type="pil")
        t_prompt = gr.Textbox(label="Compiled Trigger Prompt", interactive=False)
        t_btn.click(run_tall, [t_desc, t_gutter, t_textless, t_seed, t_steps], [t_out, t_prompt])

    with gr.Tab("2. End-to-End 1→2→3 Seamless Chain (V4-A → V4-B → V4-B)"):
        c_p1 = gr.Textbox(label="Screen 1 Prompt (V4-A Opener)", lines=3)
        c_p2 = gr.Textbox(label="Screen 2 Prompt (V4-B Mid Beat)", lines=3)
        c_p3 = gr.Textbox(label="Screen 3 Prompt (V4-B Climax, optional)", lines=3)
        with gr.Row():
            c_gutter = gr.Radio(["white", "dark", "grad"], value="dark", label="Gutter")
            c_ov = gr.Slider(0.20, 0.30, value=0.25, step=0.01, label="Overlap Ratio")
            c_gate = gr.Checkbox(value=True, label="Auto Bottom-Gutter Gating")
            c_textless = gr.Checkbox(value=False, label="Textless")
            c_seed = gr.Number(value=3003, precision=0, label="Seed")
            c_steps = gr.Slider(16, 40, value=28, step=1, label="Steps")
        c_btn = gr.Button("Generate Continuous Scroll", variant="primary")
        c_scroll = gr.Image(label="Stitched Seamless Mobile Scroll", type="pil")
        c_screens = gr.Gallery(label="Individual Screens", columns=3)
        c_report = gr.Textbox(label="Seam Diagnostics", interactive=False)
        c_btn.click(run_chain, [c_p1, c_p2, c_p3, c_gutter, c_ov, c_gate, c_textless, c_seed, c_steps], [c_scroll, c_screens, c_report])

    with gr.Tab("3. Continue From Existing Screen 1 (V4-B Dual-Control)"):
        u_prev = gr.Image(label="Upload Previous Screen (9:16)", type="pil")
        u_desc = gr.Textbox(label="Next-Screen Continuation Beat", lines=3)
        with gr.Row():
            u_gutter = gr.Radio(["white", "dark", "grad"], value="white", label="Gutter")
            u_ov = gr.Slider(0.20, 0.30, value=0.25, step=0.01, label="Overlap Ratio")
            u_gate = gr.Checkbox(value=True, label="Auto Bottom-Gutter Gating")
            u_textless = gr.Checkbox(value=False, label="Textless")
            u_seed = gr.Number(value=42, precision=0, label="Seed")
            u_steps = gr.Slider(16, 40, value=28, step=1, label="Steps")
        u_btn = gr.Button("Continue Downward (V4-B Constant 1.0)", variant="primary")
        with gr.Row():
            u_s2 = gr.Image(label="Generated Next Screen (S2)", type="pil")
            u_scroll = gr.Image(label="Stitched 1→2 Scroll", type="pil")
        u_rep = gr.Textbox(label="Seam Report", interactive=False)
        u_btn.click(run_continue, [u_prev, u_desc, u_gutter, u_ov, u_gate, u_textless, u_seed, u_steps], [u_s2, u_scroll, u_rep])


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
