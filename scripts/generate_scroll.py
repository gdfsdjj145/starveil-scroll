#!/usr/bin/env python3
"""StarVeil-Scroll V4 CLI — Generate native 1:2.6 ultra-tall strips or 1->2->3+ continuous mobile webtoons.

Examples:
  # 1) Reproduce native 1:2.6 pure-white romance strip (V4-A only):
  python scripts/generate_scroll.py --preset white_cafe_tall --out outputs/cafe_tall

  # 2) Reproduce 3-screen snow samurai continuous scroll (V4-A -> V4-B -> V4-B):
  python scripts/generate_scroll.py --preset grad_snow_samurai_3screen --out outputs/samurai_3screen

  # 3) Custom 2-screen continuation from an existing Screen 1 image:
  python scripts/generate_scroll.py --mode continue --prev-image s1.jpg --gutter white \
      --prompt "Korean modern office webtoon mid-scroll..." --out outputs/custom_s2
"""

from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image

from starveil_scroll import (
    DEFAULT_HF_REPO,
    PRESETS,
    StarVeilScrollEngine,
    build_v4a_prompt,
    build_v4b_prompt,
    stitch_scroll,
)


def main() -> None:
    ap = argparse.ArgumentParser(description="StarVeil-Scroll V4 Continuous Mobile Webtoon Generator")
    ap.add_argument("--preset", choices=sorted(PRESETS.keys()), help="Run a verified showcase preset")
    ap.add_argument("--mode", choices=["tall", "chain", "continue"], default="tall")
    ap.add_argument("--gutter", choices=["white", "dark", "grad"], default="white")
    ap.add_argument("--prompt", action="append", default=[], help="Prompt(s): pass once for tall/continue, or N times for chain")
    ap.add_argument("--prev-image", type=Path, help="Existing Screen 1 path (for --mode continue)")
    ap.add_argument("--overlap", type=float, default=0.25, help="Top overlap ratio for V4-B (0.20..0.30)")
    ap.add_argument("--no-auto-gate", action="store_true", help="Disable bottom-gutter gating in stitcher")
    ap.add_argument("--seed", type=int, default=4001)
    ap.add_argument("--steps", type=int, default=28)
    ap.add_argument("--cfg", type=float, default=4.0)
    ap.add_argument("--textless", action="store_true", help="Set when prompt contains no Chinese speech bubbles")
    ap.add_argument("--precision", choices=["fp8_lora_bf16", "bf16"], default="fp8_lora_bf16")
    ap.add_argument("--hf-repo", default=DEFAULT_HF_REPO)
    ap.add_argument("--v4a-lora", type=Path, default=None, help="Optional local path to starveil_scroll_v4a_t2i.safetensors")
    ap.add_argument("--v4b-lora", type=Path, default=None, help="Optional local path to starveil_scroll_v4b_continue.safetensors")
    ap.add_argument("--out", type=Path, default=Path("outputs/v4_run"))
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    engine = StarVeilScrollEngine(
        v4a_lora=args.v4a_lora,
        v4b_lora=args.v4b_lora,
        hf_repo=args.hf_repo,
        precision=args.precision,
    )

    if args.preset:
        cfg = PRESETS[args.preset]
        if cfg["mode"] == "tall":
            im = engine.generate_tall_2screen(
                prompt=cfg["prompt"],
                seed=cfg["seed"],
                steps=args.steps,
                cfg=args.cfg,
                has_zh=cfg["has_zh"],
            )
            out_p = args.out / f"{args.preset}.jpg"
            im.save(out_p, quality=95)
            print(f"✅ Saved native 1:2.6 scroll -> {out_p} ({im.size})")
        else:
            screens, scroll, zooms, reports = engine.generate_chain(
                prompts=cfg["prompts"],
                gutter=cfg["gutter"],
                overlap_ratio=cfg.get("overlap_ratio", args.overlap),
                seed=cfg["seed"],
                steps=args.steps,
                cfg=args.cfg,
                has_zh=cfg["has_zh"],
                auto_gate=not args.no_auto_gate,
            )
            for i, sc in enumerate(screens, 1):
                sc.save(args.out / f"{args.preset}_s{i}.jpg", quality=95)
            scroll_p = args.out / f"{args.preset}_scroll.jpg"
            scroll.save(scroll_p, quality=94)
            for i, zm in enumerate(zooms, 1):
                zm.save(args.out / f"{args.preset}_seam_{i}to{i+1}.jpg", quality=94)
            print(f"✅ Saved {len(screens)}-screen seamless scroll -> {scroll_p} ({scroll.size})")
            for rep in reports:
                print(f"   Seam {rep.seam_index}->{rep.seam_index+1}: mode={rep.mode} (prev_bottom_gutter={rep.prev_bottom_gutter_ratio:.2f})")
        return

    if not args.prompt:
        raise SystemExit("Provide either --preset <name> or at least one --prompt '...'")

    if args.mode == "tall":
        p = args.prompt[0]
        if "sv_webtoon_scroll" not in p:
            p = build_v4a_prompt(p, gutter=args.gutter, tall_2screen=True, textless=args.textless)
        im = engine.generate_tall_2screen(prompt=p, seed=args.seed, steps=args.steps, cfg=args.cfg, has_zh=not args.textless)
        out_p = args.out / "custom_tall_1to2p6.jpg"
        im.save(out_p, quality=95)
        print(f"✅ Saved custom 1:2.6 scroll -> {out_p} ({im.size})")

    elif args.mode == "continue":
        if not args.prev_image or not args.prev_image.exists():
            raise SystemExit("--mode continue requires an existing --prev-image path")
        prev_im = Image.open(args.prev_image).convert("RGB").resize((768, 1344), Image.Resampling.LANCZOS)
        p = args.prompt[0]
        if "sv_scroll_continue" not in p:
            p = build_v4b_prompt(p, gutter=args.gutter, beat="mid", textless=args.textless)
        s2 = engine.continue_next_screen(
            prev_screen=prev_im,
            prompt=p,
            gutter=args.gutter,
            overlap_ratio=args.overlap,
            seed=args.seed,
            steps=args.steps,
            cfg=args.cfg,
            lora_scale=1.0,
        )
        s2.save(args.out / "continued_s2.jpg", quality=95)
        scroll, _, reports = stitch_scroll([prev_im, s2], gutter=args.gutter, overlap_ratio=args.overlap, auto_gate=not args.no_auto_gate)
        scroll.save(args.out / "continued_1to2_scroll.jpg", quality=94)
        print(f"✅ Saved continuation -> {args.out / 'continued_1to2_scroll.jpg'} ({scroll.size}, mode={reports[0].mode})")

    else:
        formatted = []
        for idx, p in enumerate(args.prompt):
            if idx == 0:
                formatted.append(p if "sv_webtoon_scroll" in p else build_v4a_prompt(p, gutter=args.gutter, beat="start", textless=args.textless))
            else:
                beat = "climax" if idx == len(args.prompt) - 1 else "mid"
                formatted.append(p if "sv_scroll_continue" in p else build_v4b_prompt(p, gutter=args.gutter, beat=beat, breakout=(beat == "climax"), textless=args.textless))
        screens, scroll, zooms, reports = engine.generate_chain(
            prompts=formatted,
            gutter=args.gutter,
            overlap_ratio=args.overlap,
            seed=args.seed,
            steps=args.steps,
            cfg=args.cfg,
            has_zh=not args.textless,
            auto_gate=not args.no_auto_gate,
        )
        for i, sc in enumerate(screens, 1):
            sc.save(args.out / f"chain_s{i}.jpg", quality=95)
        scroll.save(args.out / "chain_seamless_scroll.jpg", quality=94)
        print(f"✅ Saved {len(screens)}-screen chain -> {args.out / 'chain_seamless_scroll.jpg'} ({scroll.size})")
        for rep in reports:
            print(f"   Seam {rep.seam_index}->{rep.seam_index+1}: mode={rep.mode} (prev_bottom_gutter={rep.prev_bottom_gutter_ratio:.2f})")


if __name__ == "__main__":
    main()
