<div align="center">

# StarVeil-Scroll V4

**Dual-Engine Open-Source LoRA for Continuous 1→3+ Screen Vertical Mobile Webtoons**  
*(Built on `Qwen/Qwen-Image` + `Qwen/Qwen-Image-Edit-2509` Dual-Control)*

[![English](https://img.shields.io/badge/README-English-1f6feb?style=for-the-badge)](README.md)
[![中文](https://img.shields.io/badge/文档-简体中文-e11d48?style=for-the-badge)](README_ZH.md)
[![Live Studio](https://img.shields.io/badge/Try_Online-StarVeil_AI-f59e0b?style=for-the-badge)](https://starveilai.com)
[![Hugging Face Weights](https://img.shields.io/badge/Hugging_Face-StarVeil--Scroll--V4-ffd21e?style=for-the-badge&logo=huggingface&logoColor=black)](https://huggingface.co/kajianAI/StarVeil-Scroll-V4)
[![Code License](https://img.shields.io/badge/Code-Apache_2.0-22c55e?style=for-the-badge)](LICENSE)
[![Weights License](https://img.shields.io/badge/Weights-CC--BY--NC--4.0-8b5cf6?style=for-the-badge)](MODEL_LICENSE.md)
[![SwanLab Logs](https://img.shields.io/badge/Training_Logs-SwanLab-0ea5e9?style=for-the-badge)](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout)

<br/>

![StarVeil-Scroll V4 Flagship Showcase](assets/hero_v4_showcase.jpg)

> **No 24–40GB GPU?** Try 1-click cloud webtoon generation, persistent OC identity vaults, 0..1 box-editing & 6-language translation at **[StarVeil AI (starveilai.com)](https://starveilai.com)** — or install our free MIT Agent Skills at **[starveil-comic-skill](https://github.com/gdfsdjj145/starveil-comic-skill)**.

</div>

---

## Why StarVeil-Scroll V4?

Standard image models — even fine-tuned anime LoRAs — generate **closed single-frame posters or cramped 4-panel collages**. They fail at the two defining grammars of serialized mobile webtoons (KakaoPage / Webtoon / Kuaikan):

1. **Vertical Breathing Rhythm**: 45%+ clean pure-white (`#FFFFFF`), pitch-black (`#050508`), or atmospheric-gradient gutters, razor-sharp slanted panels, selective art breakouts, and staggered speech-bubble ladders.
2. **Multi-Screen Continuity (`1 → 2 → 3 → N`)**: A single dramatic beat often spans **2 to 3 phone screens**, requiring strict character/outfit/lighting persistence AND physical pixel-level continuity across screen seams.

**StarVeil-Scroll V4 solves both with a Dual-Engine LoRA Architecture:**

```mermaid
flowchart LR
    P1["Story Beat 1 Prompt"] --> V4A["V4-A LoRA\n(Qwen/Qwen-Image)\nStep-Decay 1.1→0.55"]
    V4A -->|"Option A: Single-Shot 1:2.6"| TALL["640×1664 Native\n2-Screen Ultra-Tall Strip"]
    V4A -->|"Option B: Screen 1 (768×1344)"| S1["Screen 1"]
    S1 -->|"ctrl_1: Full Prev Screen\n(Identity + Style Lock)"| V4B["V4-B Dual-Control LoRA\n(Qwen/Qwen-Image-Edit-2509)\nConstant Scale = 1.0"]
    S1 -->|"ctrl_2: Bottom 25-28%\nPasted at Top of Gutter"| V4B
    P2["Story Beat 2..N Prompt"] --> V4B
    V4B --> S2["Screen 2..N"]
    S2 --> GATE["Bottom-Gutter-Gated Stitcher\n(Pixel-Lock Feather vs Breather)"]
    S1 --> GATE
    GATE --> SCROLL["Seamless 1→2→3+ Mobile Scroll"]
```

---

## Visual Showcases & Benchmarks

### 1. Native Single-Shot `1:2.6` Two-Screen Scrolls (`V4-A`, `640×1664`)

No stitching required — one forward pass produces a publication-ready 2-screen vertical rhythm with 45%+ breathing gutters, crisp border breakouts, and zero-typo Chinese typography:

| Pure-White Winter Romance (`white_cafe_tall`) | Pitch-Black Cyberpunk Action (`dark_cyber_tall`) |
| :---: | :---: |
| <img src="assets/tall_01_cafe_confession.jpg" width="340"/> | <img src="assets/tall_02_cyber_chase.jpg" width="340"/> |

---

### 2. Held-Out Unseen Story (`s04`): Base `Qwen-Image-Edit-2509` vs `V4-B` Dual-Control

Story `s04` (Office CEO Counterattack) was **100% held out from `V4-B` training**. Base `Qwen-Image-Edit-2509` awkwardly echoes Screen 1's vertical split frame, whereas `V4-B` continues cleanly downward across the pure-white gutter with locked outfits, lighting, cinematic boardroom framing, and zero-typo Chinese dialogue (`现在，谁解雇谁？`):

![Held-Out s04 Base 2509 vs V4-B Comparison](assets/compare_s04_base_vs_v4b.jpg)

<details>
<summary><b>Click to inspect the stitched 1→2 Seamless Mobile Scroll for s04 (0.00px transition)</b></summary>
<p align="center">
  <img src="assets/scroll_s04_1to2.jpg" width="420"/>
</p>
</details>

---

### 3. End-to-End 3-Screen Seamless Mobile Scroll (`V4-A → V4-B → V4-B`, `768×3360`)

Unseen twilight-indigo snow samurai duel (`grad_snow_samurai_3screen`): `V4-B` pixel-locks the drawn katana blade & grip across **Seam 1→2**, then pixel-locks the snow-covered red torii gate & shrine roof across **Seam 2→3**:

![e2e_03 3-Screen Triptych](assets/e2e_03_samurai_triptych.jpg)
![e2e_03 1:1 Seam Zoom Audit](assets/e2e_03_samurai_seams.jpg)

---

### 4. Key Ablation Finding: Why `V4-B` Must Hold Constant `scale = 1.0`

During evaluation, we discovered a subtle but critical inference rule:
- **`V4-A` (T2I)** improves line crispness under step-decay scheduling (`early=1.10 → late=0.60` for Chinese bubbles, `0.50` textless).
- **`V4-B` (Dual-Control)** **MUST stay at constant `scale = 1.0`**. Decaying `V4-B` to `0.65` in late denoising lets base `Qwen-Image-Edit-2509`'s `ctrl_1` copy bias bleed back into the top seam (causing horizontal stone steps to slice across the sword tip). Holding constant `1.0` eliminates the bleed cleanly:

![V4-B Constant 1.0 Ablation Proof](assets/e2e_02_ablation_sched_vs_const10.jpg)

---

### 5. Training Convergence Proof (`Step 0 → 2400` on SwanLab)

Full loss curves and live validation samples across training are logged publicly on **[SwanLab (`starveil-comic-layout`)](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout)**. Below is the `V4-A` convergence trajectory from base `Qwen/Qwen-Image` (full-bleed illustrations with zero gutters) to crisp serialized webtoon framing at Step 2,400:

<details>
<summary><b>Click to expand V4-A Step 0 → 600 → 1200 → 1800 → 2400 Progression Grid</b></summary>
<p align="center">
  <img src="assets/progression_v4a_0_to_2400.jpg" width="880"/>
</p>
</details>

> Read the full engineering breakdown — including our **Bottom-Gutter-Gated Stitcher** and **40× 40GB-VRAM FP8+bf16 inference recipe** — in [docs/TECHNICAL_REPORT.md](docs/TECHNICAL_REPORT.md).

---

## Model Weights & Checksums

| Model | Base Model | Rank / Steps | Size | SHA256 (Prefix) | License | Recommended Use |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`starveil_scroll_v4a_t2i.safetensors`** | `Qwen/Qwen-Image` | `r=64, α=64` · 2,400 | 1.18 GB | `76c2841489f7` | `CC-BY-NC-4.0` | Screen 1 openers & native `1:2.6` (`640×1664`) 2-screen strips |
| **`starveil_scroll_v4b_continue.safetensors`** | `Qwen/Qwen-Image-Edit-2509` | `r=64, α=64` · 1,200 | 1.18 GB | `df1eb93f9ea9` | `CC-BY-NC-4.0` | Primary Dual-Control continuation (`ctrl_1` + `ctrl_2`) |
| **`starveil_scroll_v4b_continue_000000800.safetensors`** | `Qwen/Qwen-Image-Edit-2509` | `r=64, α=64` · 800 | 1.18 GB | `2b9104fba1fd` | `CC-BY-NC-4.0` | Lighter-fit alternative with slightly higher layout freedom |

- **Hugging Face Hub (Official Download)**: [kajianAI/StarVeil-Scroll-V4](https://huggingface.co/kajianAI/StarVeil-Scroll-V4) *(auto-downloaded by `StarVeilScrollEngine`)*

---

## Quickstart (Single 24–40GB GPU Ready!)

Our `fp8_lora_bf16` loader quantizes **only frozen base `nn.Linear` weights** via `torchao` `Float8WeightOnlyConfig()` while keeping **all LoRA adapters in pure `bf16`** — fitting cleanly on a single A100-40GB / RTX 5090 / 4090 at **~1.5 s/it (~55s per screen)** (40× faster than PCIe block offloading!).

### 1. Install

```bash
git clone https://github.com/gdfsdjj145/starveil-scroll.git
cd starveil-scroll
pip install -r requirements.txt
```

### 2. CLI Generation

```bash
# Reproduce the native 1:2.6 Pure-White Cafe Romance 2-screen scroll (V4-A):
python scripts/generate_scroll.py --preset white_cafe_tall --out outputs/cafe_tall

# Reproduce the native 1:2.6 Pitch-Black Cyberpunk Chase scroll (V4-A):
python scripts/generate_scroll.py --preset dark_cyber_tall --out outputs/cyber_tall

# Reproduce the full 3-screen Snow Samurai continuous scroll (V4-A -> V4-B -> V4-B):
python scripts/generate_scroll.py --preset grad_snow_samurai_3screen --out outputs/samurai_3screen

# Or using locally downloaded .safetensors weights:
python scripts/generate_scroll.py \
  --preset grad_snow_samurai_3screen \
  --v4a-lora ./checkpoints/starveil_scroll_v4a_t2i.safetensors \
  --v4b-lora ./checkpoints/starveil_scroll_v4b_continue.safetensors \
  --out outputs/samurai_local
```

### 3. Python API (5 Lines)

```python
from starveil_scroll import StarVeilScrollEngine, PRESETS

engine = StarVeilScrollEngine(precision="fp8_lora_bf16")  # or "bf16" on 80GB A100/H100
screens, scroll, seam_zooms, reports = engine.generate_chain(
    prompts=PRESETS["grad_snow_samurai_3screen"]["prompts"],
    gutter="grad",
    overlap_ratio=0.25,
    auto_gate=True,  # Bottom-gutter gating prevents ghosting on dense bottom panels
)
scroll.save("my_3screen_webtoon.jpg", quality=94)
```

### 4. Interactive Gradio Studio

```bash
python scripts/app_gradio.py
```

---

## Trigger Words Cheat Sheet

| Category | Tokens | Effect |
| :--- | :--- | :--- |
| **Engine Core** | `sv_webtoon_scroll` (V4-A) · `sv_scroll_continue` (V4-B) | Activates serialized mobile webtoon grammar / dual-control continuation |
| **Beat Position** | `sv_scroll_start` · `sv_scroll_mid` · `sv_scroll_climax` · `sv_scroll_tall` | Controls opener / mid-scroll / explosive climax / native `1:2.6` 2-screen rhythm |
| **Gutter Atmosphere** | `sv_white_gutter` · `sv_dark_gutter` · `sv_grad_gutter` | Pure white (`#FFFFFF`), pitch-black void (`#050508`), or twilight/rain gradient |
| **Stylistic Controls** | `sv_breakout` · `textless` | Selective border breakouts (hair, ribbons, sparks, blades) / bubble-free silent mode |

---

## Known Limitations (Honest Audit)

We believe in brutally honest model cards:
1. **Clipped Bottom Bubbles on Screen 1**: If `V4-A` places a second speech bubble too close to `y = H` (cutting off half a line), `V4-B` may erase the broken bubble and redraw from `y = 0`. Keep Screen 1 bottom margins clean or enable `auto_gate=True`.
2. **Dense Full-Bleed Bottom Edges**: When Screen *i* ends on a full-width dense panel (bottom gutter `< 15%`) and Screen *i+1* starts with a clean gutter, blind 25% alpha-blending causes leg/edge ghosting. Our built-in **`auto_gate=True`** automatically detects this and switches to a clean `112px` gutter breather.
3. **Training Data Scope**: Raw training datasets remain proprietary to StarVeil AI; sanitized reference `ai-toolkit` training YAML configs are provided in `configs/`.

---

## Licensing & Commercial Use (Open-Core)

- **Source Code, Stitcher, Scripts & Docs**: Licensed under **[Apache-2.0](LICENSE)** (free for personal & commercial software use).
- **Trained LoRA Weights (`V4-A`, `V4-B`)**: Licensed under **[CC-BY-NC-4.0](MODEL_LICENSE.md)** (free for research, fan comics, and non-commercial workflows with attribution).
- **Need Commercial Rights or Zero-GPU Cloud Publishing?**  
  Visit **[StarVeil AI (starveilai.com)](https://starveilai.com)** for commercial webtoon production, persistent OC character vaults, multi-page continuity, and API/MCP studio access.

---

## Acknowledgments & Citation

- Base models: Alibaba Qwen [`Qwen/Qwen-Image`](https://huggingface.co/Qwen/Qwen-Image) & [`Qwen/Qwen-Image-Edit-2509`](https://huggingface.co/Qwen/Qwen-Image-Edit-2509)
- Training framework: Ostris [`ai-toolkit`](https://github.com/ostris/ai-toolkit)
- Experiment tracking: [SwanLab (`starveil-comic-layout`)](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout)

```bibtex
@misc{starveil_scroll_v4_2026,
  title   = {StarVeil-Scroll V4: Dual-Engine Continuous Vertical Mobile Webtoon Generation with Qwen-Image and Dual-Control Qwen-Image-Edit-2509},
  author  = {Kajian and StarVeil AI},
  year    = {2026},
  url     = {https://github.com/gdfsdjj145/starveil-scroll}
}
```
