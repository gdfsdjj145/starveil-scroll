# StarVeil-Scroll V4 Technical Report

**From Single-Screen Poster Collages (V3) to Continuous 1→3+ Screen Serialized Mobile Webtoons (V4)**

---

## 1. The Core Problem: Why Standard Diffusion Models Fail Mobile Webtoons

During our earlier **V3** iteration (`Qwen/Qwen-Image` + FlowMatch-DPO), we achieved high single-image aesthetics (`8.87/10` static, `9.12/10` scheduled). Yet when viewed on an actual smartphone screen, V3 still suffered from **"Single-Poster Syndrome"**:
- Symmetrical 3-tier feathered vignette collages trying to cram an entire story into one closed `9:16` canvas.
- Insufficient breathing whitespace (`< 20%`), zero vertical scroll gravity, and hard closed borders at `y = H` that could never flow naturally into a second screen.

Real top-charting Korean/Chinese mobile webtoons (KakaoPage / Webtoon / Kuaikan) obey a fundamentally different spatial grammar:
- **1–2 sparse asymmetric crisp-bordered slanted panels per screen**, **45%–60% clean breathing gutters** (`#FFFFFF`, `#050508`, or atmospheric gradient), **selective breakouts** (ribbons, blades, lightning, snow), **staggered speech-bubble ladders**, and **open-ended bottom seams** meant to continue onto Screen 2 and Screen 3.

---

## 2. Dual-Engine V4 Architecture

Rather than forcing a single T2I model to hallucinate 3000+ px tall images in one pass (which collapses aspect-ratio coherence and VRAM), V4 decomposes serialized mobile scrolling into two specialized LoRA adapters (`rank=64, alpha=64`, `bf16` weights):

### Engine A — `starveil_scroll_v4a_t2i` (`Qwen/Qwen-Image`)
- **Dataset**: 71 human-QA-verified multi-aspect serialized mobile samples spanning pure white (`sv_white_gutter`), pitch-black void (`sv_dark_gutter`), and twilight/rain gradients (`sv_grad_gutter`):
  - `43` × `9:16` (`768×1344`) clean openers (`sv_scroll_start`), clean-top mid beats (`sv_scroll_mid`), and explosive climaxes (`sv_scroll_climax`).
  - `28` × `1:2.6` (`640×1664`) native two-screen ultra-tall strips (`sv_scroll_tall`).
- **Training**: 2,400 steps on single NVIDIA A100-40GB (`2h36m`), `lr=1e-4` cosine to `1e-5`, `adamw8bit`, EMA `0.99`, `torchao` `float8` base + pure `bf16` LoRA (`ai-toolkit`, SwanLab run [`ziutw0p9`](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout/runs/ziutw0p9)).
- **Result**: Eliminated single-poster collage bias completely; native `1:2.6` single-shot strips scored **`9.48/10`** across both romance and dark action.

![V4-A Training Evolution Step 0 to Step 2400](../assets/progression_v4a_0_to_2400.jpg)

### Engine B — `starveil_scroll_v4b_continue` (`Qwen/Qwen-Image-Edit-2509` Dual-Control)
- **Dataset**: 28 verified exact dual-control continuation triplets `(ctrl_1, ctrl_2) → target`:
  - **`ctrl_1` (`prev_full`)**: Full previous `9:16` screen — locks character faces, hair, outfits, lighting palette, and crisp slanted panel brushwork.
  - **`ctrl_2` (`top_overlap`)**: Bottom 25%–28% of the previous screen pasted at `y = 0` on a clean gutter canvas — anchors physical `0.00px` pixel continuation across the seam.
- **Training**: 1,200 steps @ `resolution: [768]` on single A100-40GB (`~8h15m`), `rank=64/alpha=64`, `torchao` `float8` base + pure `bf16` LoRA (SwanLab run [`p55bfwtl`](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout/runs/p55bfwtl)).
- **Held-Out Generalization (`s04`)**: On a 100% unseen story (`s04`, Office CEO Revenge), base `Qwen-Image-Edit-2509` copies Screen 1's vertical split frame, whereas `V4-B` locks the exact top gutter/bubble arc and advances into a dramatic slanted counterattack panel with zero-typo Chinese dialogue.

---

## 3. Critical Engineering Findings & Battle-Tested Fixes

### Finding 1: `transformers 5.27.0` Silent Weight-Loading Bug on `Qwen2.5-VL`
During single-A100 bring-up, upgrading `transformers` to `5.27.0` silently broke `Qwen25VLTextEncoder` checkpoint key mapping (`model.layers.*` vs `model.language_model.layers.*`), leaving all 28 language-model layers randomly initialized (`391/391` loaded, `338` missing). Pinning `transformers==5.5.3` + `diffusers@c9438378` (and uninstalling conflicting `kernels`) restored clean `729/729` weight loading with zero missing keys.

### Finding 2: 40GB A100 Zero-Overlap `low_vram` Training + 40× Faster Inference
- **Training (`ai-toolkit` on 40GB VRAM)**: Two fixes prevented OOM during latent/text caching: (a) setting `TEXT_EMBED_CACHE_BATCH = 1` (upstream batched 16 long prompts through `Qwen2.5-VL` only to discard them for non-batchable `PromptEmbeds`), and (b) enforcing strict GPU mutual exclusion between `transformer` (~20.4 GB FP8) and `text_encoder` (~8.2 GB FP8) inside `get_prompt_embeds` / `get_noise_prediction` under `torch.no_grad()`.
- **Inference (`40×` Speedup on 40GB VRAM)**: Naive `diffusers` block-level CPU offloading (`use_stream=False`) copies ~40 GB over PCIe every denoising step, taking **~34 minutes per image** (`73 s/it`). Quantizing **only frozen base `nn.Linear` layers** via `torchao` `Float8WeightOnlyConfig()` while keeping **all `lora_A`/`lora_B` adapters in pure `bf16`** keeps the entire transformer HBM-resident (~20.4 GB VRAM), slashing generation time to **`1.5 s/it` (~55s per screen)** — **40× faster** with zero LoRA precision loss.

### Finding 3: Controlled Ablation — `V4-A` Scheduled vs `V4-B` Constant `1.0`
Applying V3's late-step LoRA decay (`1.05 → 0.65` at step 14/28) to `V4-B` caused a subtle failure on `e2e_02_dark_flame_knight`: weakening the adapter mid-denoising allowed base `Qwen-Image-Edit-2509`'s `ctrl_1` copy-prior to bleed back into the top seam (horizontal volcanic stone steps cutting across the fiery sword tip).

Running a controlled ablation holding **`V4-B` constant at `scale = 1.0`** cleanly removed the stone-step artifact and locked the blazing fire ribbon straight out of the greatsword tip into the golden-eye slit (`assets/e2e_02_ablation_sched_vs_const10.jpg`).

### Finding 4: Bottom-Gutter-Gated Seamless Stitcher (`starveil_scroll/stitcher.py`)
End-to-end visual auditing revealed two distinct seam regimes:
1. **Clean Gutter / Single-Element Anchor (`s04`, `e2e_01` 2→3, `e2e_03` 1→2 & 2→3)**: `V4-B` locks top overlap pixels with low L1 error → standard `25%` overlap + `64px` linear alpha feather produces near-`0.00px` invisible joins.
2. **Dense Full-Bleed Bottom Edge (`e2e_02` S2→S3)**: When Screen *i* ends flush on dense artwork (`bottom_gutter_ratio < 0.15`) and Screen *i+1* opens with a pure gutter (`top_gutter_ratio >= 0.45`), blind `25%–28%` overlap blending creates ghosted cross-panel overlap.

Our production stitcher (`auto_gate=True`) measures both `bottom_gutter_ratio`, `top_gutter_ratio`, and overlap L1 mismatch automatically:
- On `e2e_03` (katana blade & torii gate locks), both seams stay in **`pixel_locked_overlap`** mode.
- On `e2e_02` Seam `2→3` (`prev_bottom=0.081`, `next_top=0.955`), it automatically switches to **`gated_gutter_breather`** (`0%` overlap + `112px` pure `#050508` breather band), eliminating 100% of leg ghosting.

---

## 4. Objective Evaluation Summary (SwanLab Run [`n3m88gu5`](https://swanlab.cn/@gdfsdjj145/starveil-comic-layout/runs/n3m88gu5))

| Dimension | V3 Flagship (DPO) | V4-A Native `1:2.6` | V4-A + V4-B (Blind) | V4-A + V4-B (Production Gated) |
| :--- | :---: | :---: | :---: | :---: |
| True Mobile Scroll Grammar (Anti-Poster) | 6.8 | **9.6** | 9.3 | **9.4** |
| Panel Geometry & Cinematic Angles | 9.0 | **9.5** | 9.3 | **9.3** |
| Cross-Screen Character/Style Lock | N/A | **9.4** | 9.1 | **9.1** |
| Physical Seam Continuity | N/A | **10.0** | 8.2 | **9.3** |
| Chinese Speech Bubble Zero-Typo | 9.1 | **9.3** | 9.2 | **9.2** |
| Line Crispness & Gutter Purity | 9.2 | **9.4** | 9.0 | **9.2** |
| **Overall Objective Score** | **8.87 / 9.12** | **9.48 / 10** | **8.85 / 10** | **9.30 / 10** |
