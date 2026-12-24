#!/usr/bin/env python3
"""Stage 1 (M1): generate per-view SDXL design images into <run_dir>/views/.

Runs in generation-env; invoked via:  python pipeline.py views <slug>
"""

import argparse
from pathlib import Path

import torch
import yaml
from diffusers import DiffusionPipeline

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs" / "base.yaml"

DTYPES = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dir")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    prompt = (run_dir / "prompt.txt").read_text().strip()
    config = yaml.safe_load(CONFIG_PATH.read_text())
    dtype = DTYPES[config["dtype"]]

    print(f"loading {config['model_id']} ({config['dtype']}) ...")
    pipe = DiffusionPipeline.from_pretrained(
        config["model_id"], torch_dtype=dtype, use_safetensors=True
    )
    # Keep peak VRAM low enough for an 8 GB card next to an active desktop.
    pipe.enable_model_cpu_offload()

    # Shared seed: re-seed per view so all four images start from the
    # same initial noise, improving cross-view consistency.
    for name, template in config["views"].items():
        full_prompt = f"{template.format(prompt=prompt)}, {config['style_suffix'].strip()}"
        generator = torch.Generator(device="cuda").manual_seed(config["seed"])
        image = pipe(
            full_prompt,
            negative_prompt=config["negative_prompt"].strip(),
            num_inference_steps=config["steps"],
            guidance_scale=config["guidance_scale"],
            height=config["resolution"],
            width=config["resolution"],
            generator=generator,
        ).images[0]
        out_path = run_dir / "views" / f"{name}.png"
        image.save(out_path)
        print(f"wrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
