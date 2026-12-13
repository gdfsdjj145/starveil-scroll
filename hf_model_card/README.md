---
license: cc-by-nc-4.0
base_model:
  - Qwen/Qwen-Image
  - Qwen/Qwen-Image-Edit-2509
tags:
  - lora
  - diffusers
  - qwen-image
  - qwen-image-edit
  - webtoon
  - comic
  - manhwa
  - continuous-scroll
  - starveil-ai
language:
  - zh
  - en
pipeline_tag: text-to-image
---

# StarVeil-Scroll V4 — Dual-Engine Continuous Mobile Webtoon LoRAs

**StarVeil-Scroll V4** is a Dual-Engine LoRA suite built by **[StarVeil AI](https://starveilai.com)** for generating **true serialized vertical mobile webtoons** (1→3+ seamless screens & native `1:2.6` ultra-tall two-screen scrolls) with generous 45%+ breathing gutters, crisp slanted panels, selective border breakouts, and clean Chinese/English speech bubbles.

- **GitHub Repository (Code, Stitcher, Gradio UI & Technical Report)**: https://github.com/gdfsdjj145/starveil-scroll
- **Try Online (Zero GPU Required · Commercial Ready)**: https://starveilai.com
- **Training & Eval Logs (SwanLab)**: https://swanlab.cn/@gdfsdjj145/starveil-comic-layout

![StarVeil-Scroll V4 Showcase](assets/hero_v4_showcase.jpg)

## Included Weights (`rank=64, alpha=64, bf16`)

| File | Base Model | Steps | Size | SHA256 (Prefix) | Role |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `starveil_scroll_v4a_t2i.safetensors` | `Qwen/Qwen-Image` | 2,400 | 1.18 GB | `76c2841489f7` | Screen 1 opener (`768×1344`) & native `1:2.6` (`640×1664`) 2-screen scroll |
| `starveil_scroll_v4b_continue.safetensors` | `Qwen/Qwen-Image-Edit-2509` | 1,200 | 1.18 GB | `df1eb93f9ea9` | Dual-Control continuation (`ctrl_1=prev_full`, `ctrl_2=top_25%_overlap`) |
| `starveil_scroll_v4b_continue_000000800.safetensors` | `Qwen/Qwen-Image-Edit-2509` | 800 | 1.18 GB | `2b9104fba1fd` | Lighter-fit alternative continuation checkpoint |

## Quick Usage

Install from GitHub (`https://github.com/gdfsdjj145/starveil-scroll`):

```python
from starveil_scroll import StarVeilScrollEngine, PRESETS

engine = StarVeilScrollEngine(precision="fp8_lora_bf16")
screens, scroll, zooms, reports = engine.generate_chain(
    prompts=PRESETS["grad_snow_samurai_3screen"]["prompts"],
    gutter="grad",
    overlap_ratio=0.25,
    auto_gate=True,
)
scroll.save("samurai_3screen_scroll.jpg", quality=94)
```

### Recommended Inference Settings (Ablation-Verified)
- **V4-A (`Qwen/Qwen-Image`)**: Step-decay LoRA weight `1.10 → 0.60` (with Chinese bubbles) or `1.10 → 0.50` (textless), `28` steps, `true_cfg_scale=4.0`.
- **V4-B (`Qwen/Qwen-Image-Edit-2509`)**: **Hold CONSTANT `scale = 1.0`** across all 28 steps (decaying `V4-B` below `1.0` allows base-model `ctrl_1` copy bleed). Pass `image=[prev_screen_full, ctrl2_top_overlap]`.

## Trigger Tokens
- **V4-A**: `sv_webtoon_scroll`, `sv_scroll_start` / `sv_scroll_mid` / `sv_scroll_climax` / `sv_scroll_tall`, `sv_white_gutter` / `sv_dark_gutter` / `sv_grad_gutter`, `sv_breakout`, `textless`
- **V4-B**: `sv_scroll_continue`, `sv_scroll_mid` / `sv_scroll_climax`, `sv_white_gutter` / `sv_dark_gutter` / `sv_grad_gutter`, `sv_breakout`, `textless`

## License
- **Model Weights**: **CC-BY-NC-4.0** (Non-Commercial; attribution required to StarVeil AI).
- **Commercial License / Cloud API / Managed Studio**: Available at **[https://starveilai.com](https://starveilai.com)**.
