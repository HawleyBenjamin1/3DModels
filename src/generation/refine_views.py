#!/usr/bin/env python3
"""Stage 2 (M2): refine views via SDXL img2img and extract alpha into <run_dir>/alpha/.

Runs in generation-env; invoked via:  python pipeline.py refine <slug>

Reads:   <run_dir>/views/{front,side,top,iso}.png
Writes:  <run_dir>/alpha/<view>.png  (RGBA, transparent background)

Refinement uses the same seed as base generation at low denoise strength,
preserving cross-view consistency while cleaning up artifacts. Background
removal is a border-connected flood-fill on near-white pixels, so white
parts of the object itself are preserved.
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
import yaml
from PIL import Image
from diffusers import StableDiffusionXLImg2ImgPipeline

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs" / "base.yaml"

DTYPES = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}


def extract_alpha(image: Image.Image, tolerance: int = 12) -> Image.Image:
    """Remove the border-connected near-white background; return RGBA."""
    rgb = np.array(image.convert("RGB"))
    h, w = rgb.shape[:2]

    # Flood-fill from border seeds marks the background in mask (offset by 1).
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flags = 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8)
    diff = (tolerance,) * 3
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    # Mid-edge seeds catch white bands the corners miss.
    seeds += [(w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]
    for seed in seeds:
        cv2.floodFill(rgb, mask, seed, (0, 0, 0), loDiff=diff, upDiff=diff, flags=flags)

    bg = mask[1:-1, 1:-1]

    # Light feathering so cut edges aren't hard-aliased.
    bg = cv2.GaussianBlur(bg, (5, 5), 0)

    alpha = 255 - bg
    rgba = np.dstack([np.array(image.convert("RGB")), alpha])
    return Image.fromarray(rgba, "RGBA")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dir")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    config = yaml.safe_load(CONFIG_PATH.read_text())
    dtype = DTYPES[config["dtype"]]
    views_dir = run_dir / "views"
    alpha_dir = run_dir / "alpha"
    alpha_dir.mkdir(parents=True, exist_ok=True)

    missing = [
        name for name in config["views"] if not (views_dir / f"{name}.png").exists()
    ]
    if missing:
        sys.exit(f"error: missing views: {', '.join(missing)} — run 'views' first")

    print(f"loading img2img for {config['model_id']} ({config['dtype']}) ...")
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained(
        config["model_id"], torch_dtype=dtype, use_safetensors=True
    )
    # Keep peak VRAM low enough for an 8 GB card next to an active desktop.
    pipe.enable_model_cpu_offload()

    # Shared seed: same as base generation so refinement nudges each view
    # along rather than reshuffling the design.
    for name in config["views"]:
        src = views_dir / f"{name}.png"
        print(f"refining {name} ...", flush=True)
        generator = torch.Generator(device="cuda").manual_seed(config["seed"])
        refined = pipe(
            config["style_suffix"].strip(),
            image=Image.open(src).convert("RGB"),
            strength=config["refine"]["strength"],
            num_inference_steps=config["refine"]["steps"],
            negative_prompt=config["negative_prompt"].strip(),
            height=config["resolution"],
            width=config["resolution"],
            generator=generator,
        ).images[0]
        out_path = alpha_dir / f"{name}.png"
        extract_alpha(refined).save(out_path)
        print(f"wrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
