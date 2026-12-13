#!/usr/bin/env python3
"""One-command Hugging Face Hub publisher for StarVeil-Scroll V4 weights & Model Card.

Usage:
  1. Authenticate once: `uvx --from huggingface_hub hf auth login` (or export HF_TOKEN=hf_...)
  2. Run:
     python scripts/upload_to_hf.py --repo-id <your-hf-username>/StarVeil-Scroll-V4 \
         --ckpt-dir /Users/dujiajian/.gemini/antigravity/scratch/starveil-webtoon-lora/v4/checkpoints
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from huggingface_hub import HfApi

WEIGHT_FILES = [
    "starveil_scroll_v4a_t2i.safetensors",
    "starveil_scroll_v4b_continue.safetensors",
    "starveil_scroll_v4b_continue_000000800.safetensors",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-id", default="kajianAI/StarVeil-Scroll-V4", help="Target HF repo, e.g. kajianAI/StarVeil-Scroll-V4")
    ap.add_argument("--ckpt-dir", type=Path, required=True, help="Directory holding the verified .safetensors weights")
    ap.add_argument("--private", action="store_true", help="Create as private HF repo first")
    args = ap.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    api = HfApi()
    who = api.whoami()
    print(f"🔑 Authenticated on Hugging Face as: {who.get('name', who)}")

    api.create_repo(repo_id=args.repo_id, repo_type="model", exist_ok=True, private=args.private)
    print(f"📦 Ready HF repo: https://huggingface.co/{args.repo_id}")

    checksums = []
    for fname in WEIGHT_FILES:
        fp = args.ckpt_dir / fname
        if not fp.exists():
            raise FileNotFoundError(f"Missing weight file: {fp}")
        digest = sha256_file(fp)
        checksums.append(f"{digest}  {fname}")
        print(f"⬆️ Uploading {fname} ({fp.stat().st_size/1e6:.1f} MB, sha256={digest[:12]})...")
        api.upload_file(
            path_or_fileobj=str(fp),
            path_in_repo=fname,
            repo_id=args.repo_id,
            repo_type="model",
        )

    sha_path = repo_root / "hf_model_card" / "SHA256SUMS.txt"
    sha_path.write_text("\n".join(checksums) + "\n", encoding="utf-8")

    for src, dst in [
        (repo_root / "hf_model_card" / "README.md", "README.md"),
        (repo_root / "MODEL_LICENSE.md", "MODEL_LICENSE.md"),
        (sha_path, "SHA256SUMS.txt"),
    ]:
        print(f"⬆️ Uploading {dst}...")
        api.upload_file(path_or_fileobj=str(src), path_in_repo=dst, repo_id=args.repo_id, repo_type="model")

    # Upload showcase images so Model Card renders natively on Hugging Face!
    assets_dir = repo_root / "assets"
    if assets_dir.exists():
        api.upload_folder(
            folder_path=str(assets_dir),
            path_in_repo="assets",
            repo_id=args.repo_id,
            repo_type="model",
            allow_patterns=["*.jpg", "*.png"],
        )

    print(f"🎉 Published StarVeil-Scroll V4 -> https://huggingface.co/{args.repo_id}")


if __name__ == "__main__":
    main()
