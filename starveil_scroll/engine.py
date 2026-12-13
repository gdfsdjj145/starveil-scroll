"""StarVeil-Scroll V4 Dual-Engine Inference (V4-A Qwen-Image + V4-B Qwen-Image-Edit-2509).

Verified production defaults:
  - V4-A (Screen 1 & native 1:2.6 ultra-tall): step-decay LoRA schedule (1.10 -> 0.60 ZH / 0.50 textless)
  - V4-B (Screens 2..N dual-control): CONSTANT LoRA scale=1.0 (ablation-proven to lock ctrl_2 pixels and
    prevent base Qwen-Image-Edit-2509 ctrl_1 copy-bleed!)
  - 24-40GB VRAM mode (`fp8_lora_bf16`): quantizes ONLY frozen base Linear layers via torchao Float8WeightOnlyConfig
    while keeping all LoRA adapters 100% pure bf16 (~1.5 s/it on A100-40GB, 40x faster than PCIe block offload).
"""

from __future__ import annotations

import gc
from pathlib import Path
from typing import Literal

import torch
from PIL import Image
from diffusers import QwenImageEditPlusPipeline, QwenImagePipeline
from huggingface_hub import hf_hub_download

from .stitcher import GutterStyle, SeamReport, make_overlap_ctrl, stitch_scroll

DEFAULT_HF_REPO = "gdfsdjj145/StarVeil-Scroll-V4"
V4A_FILENAME = "starveil_scroll_v4a_t2i.safetensors"
V4B_FILENAME = "starveil_scroll_v4b_continue.safetensors"

PrecisionMode = Literal["fp8_lora_bf16", "bf16"]


def _quantize_base_keep_lora_bf16(transformer: torch.nn.Module) -> None:
    """Quantize frozen base Linear weights to FP8 (~20GB VRAM) while keeping LoRA layers pure bf16."""
    from torchao.quantization.quant_api import Float8WeightOnlyConfig, quantize_

    cfg = Float8WeightOnlyConfig()

    def _flt(m: torch.nn.Module, fqn: str) -> bool:
        return isinstance(m, torch.nn.Linear) and "lora_" not in fqn

    blocks = getattr(transformer, "transformer_blocks", None)
    if blocks is not None:
        for blk in blocks:
            blk.to("cuda")
            quantize_(blk, cfg, filter_fn=_flt)
            blk.to("cpu")
        torch.cuda.empty_cache()
    else:
        transformer.to("cuda")
        quantize_(transformer, cfg, filter_fn=_flt)
        transformer.to("cpu")
        torch.cuda.empty_cache()


def _resolve_lora_path(local_or_none: str | Path | None, hf_repo: str, filename: str) -> str:
    if local_or_none is not None:
        p = Path(local_or_none)
        if p.exists():
            return str(p)
        raise FileNotFoundError(f"Local LoRA checkpoint not found: {p}")
    return hf_hub_download(repo_id=hf_repo, filename=filename)


class StarVeilScrollEngine:
    """Memory-managed Dual-Engine runner for V4-A (T2I / 1:2.6 Tall) and V4-B (Dual-Control Continuation)."""

    def __init__(
        self,
        v4a_lora: str | Path | None = None,
        v4b_lora: str | Path | None = None,
        hf_repo: str = DEFAULT_HF_REPO,
        base_v4a: str = "Qwen/Qwen-Image",
        base_v4b: str = "Qwen/Qwen-Image-Edit-2509",
        precision: PrecisionMode = "fp8_lora_bf16",
        device: str = "cuda",
    ) -> None:
        self.v4a_lora = v4a_lora
        self.v4b_lora = v4b_lora
        self.hf_repo = hf_repo
        self.base_v4a = base_v4a
        self.base_v4b = base_v4b
        self.precision = precision
        self.device = device
        self._pipe_a: QwenImagePipeline | None = None
        self._pipe_b: QwenImageEditPlusPipeline | None = None

    def unload_all(self) -> None:
        self._pipe_a = None
        self._pipe_b = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _ensure_v4a(self) -> QwenImagePipeline:
        if self._pipe_a is not None:
            return self._pipe_a
        if self._pipe_b is not None:
            self._pipe_b = None
            gc.collect()
            torch.cuda.empty_cache()

        lora_path = _resolve_lora_path(self.v4a_lora, self.hf_repo, V4A_FILENAME)
        pipe = QwenImagePipeline.from_pretrained(
            self.base_v4a, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True
        )
        pipe.load_lora_weights(lora_path, adapter_name="v4")
        if self.precision == "fp8_lora_bf16":
            _quantize_base_keep_lora_bf16(pipe.transformer)
            gc.collect()
            pipe.enable_model_cpu_offload()
            pipe.vae.enable_tiling()
        else:
            pipe.to(self.device)
        self._pipe_a = pipe
        return pipe

    def _ensure_v4b(self) -> QwenImageEditPlusPipeline:
        if self._pipe_b is not None:
            return self._pipe_b
        if self._pipe_a is not None:
            self._pipe_a = None
            gc.collect()
            torch.cuda.empty_cache()

        lora_path = _resolve_lora_path(self.v4b_lora, self.hf_repo, V4B_FILENAME)
        pipe = QwenImageEditPlusPipeline.from_pretrained(
            self.base_v4b, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True
        )
        pipe.load_lora_weights(lora_path, adapter_name="v4")
        pipe.set_adapters(["v4"], adapter_weights=[1.0])
        if self.precision == "fp8_lora_bf16":
            _quantize_base_keep_lora_bf16(pipe.transformer)
            gc.collect()
            pipe.enable_model_cpu_offload()
            pipe.vae.enable_tiling()
        else:
            pipe.to(self.device)
        self._pipe_b = pipe
        return pipe

    def generate_v4a(
        self,
        prompt: str,
        width: int = 768,
        height: int = 1344,
        seed: int = 42,
        steps: int = 28,
        cfg: float = 4.0,
        has_zh: bool = True,
        lora_scale: float = 1.0,
        use_step_schedule: bool = True,
    ) -> Image.Image:
        """Generate a 9:16 Screen 1 (768x1344) or native 1:2.6 2-screen ultra-tall strip (640x1664)."""
        pipe = self._ensure_v4a()
        gen = torch.Generator(self.device).manual_seed(seed)

        kwargs = dict(
            prompt=prompt,
            negative_prompt=" ",
            width=width,
            height=height,
            num_inference_steps=steps,
            true_cfg_scale=cfg,
            generator=gen,
        )
        if use_step_schedule:
            early = lora_scale * 1.10
            late = lora_scale * (0.60 if has_zh else 0.50)
            switch_step = 13 if has_zh else 11
            pipe.set_adapters(["v4"], adapter_weights=[early])

            def _cb(p, step_idx, timestep, cb_kwargs):
                if step_idx == switch_step:
                    p.set_adapters(["v4"], adapter_weights=[late])
                return cb_kwargs

            kwargs["callback_on_step_end"] = _cb
        else:
            pipe.set_adapters(["v4"], adapter_weights=[lora_scale])

        return pipe(**kwargs).images[0]

    def generate_tall_2screen(
        self,
        prompt: str,
        seed: int = 4001,
        steps: int = 28,
        cfg: float = 4.0,
        has_zh: bool = True,
    ) -> Image.Image:
        """Single-shot native 1:2.6 (640x1664) two-screen ultra-tall webtoon scroll."""
        return self.generate_v4a(
            prompt=prompt,
            width=640,
            height=1664,
            seed=seed,
            steps=steps,
            cfg=cfg,
            has_zh=has_zh,
            use_step_schedule=True,
        )

    def continue_next_screen(
        self,
        prev_screen: Image.Image,
        prompt: str,
        gutter: GutterStyle = "white",
        overlap_ratio: float = 0.25,
        seed: int = 42,
        steps: int = 28,
        cfg: float = 4.0,
        lora_scale: float = 1.0,
    ) -> Image.Image:
        """Continue directly below `prev_screen` using V4-B Dual-Control at CONSTANT scale=1.0."""
        pipe = self._ensure_v4b()
        w, h = prev_screen.size
        ctrl1 = prev_screen.convert("RGB")
        ctrl2 = make_overlap_ctrl(ctrl1, gutter=gutter, overlap_ratio=overlap_ratio)

        # Ablation-verified: V4-B MUST hold constant scale=1.0 to preserve ctrl_2 pixel locking.
        pipe.set_adapters(["v4"], adapter_weights=[lora_scale])
        gen = torch.Generator(self.device).manual_seed(seed)
        return pipe(
            image=[ctrl1, ctrl2],
            prompt=prompt,
            negative_prompt=" ",
            width=w,
            height=h,
            num_inference_steps=steps,
            true_cfg_scale=cfg,
            generator=gen,
        ).images[0]

    def generate_chain(
        self,
        prompts: list[str],
        gutter: GutterStyle = "white",
        overlap_ratio: float = 0.25,
        seed: int = 3001,
        steps: int = 28,
        cfg: float = 4.0,
        has_zh: bool = True,
        auto_gate: bool = True,
    ) -> tuple[list[Image.Image], Image.Image, list[Image.Image], list[SeamReport]]:
        """End-to-end 1->2->...->N continuous vertical mobile webtoon scroll generation."""
        if not prompts:
            raise ValueError("prompts must contain at least Screen 1 prompt")

        s1 = self.generate_v4a(
            prompt=prompts[0],
            width=768,
            height=1344,
            seed=seed,
            steps=steps,
            cfg=cfg,
            has_zh=has_zh,
        )
        screens = [s1]
        for idx, p in enumerate(prompts[1:], start=1):
            nxt = self.continue_next_screen(
                prev_screen=screens[-1],
                prompt=p,
                gutter=gutter,
                overlap_ratio=overlap_ratio,
                seed=seed + idx * 10,
                steps=steps,
                cfg=cfg,
                lora_scale=1.0,
            )
            screens.append(nxt)

        scroll, zooms, reports = stitch_scroll(
            screens, gutter=gutter, overlap_ratio=overlap_ratio, auto_gate=auto_gate
        )
        return screens, scroll, zooms, reports
