#!/usr/bin/env python3
"""Text-to-3D pipeline orchestrator (stdlib only).

Each stage runs in its own venv; stages exchange data only via files
under runs/<slug>/:  views/*.png -> alpha/*.png -> part_spec.yaml -> out/*.

Usage:
    python pipeline.py new <slug> "<prompt>"
    python pipeline.py direct <slug> "<functional description>"
    python pipeline.py views <slug>
    python pipeline.py refine <slug>
    python pipeline.py analyze <slug>
    python pipeline.py cad <slug>
    python pipeline.py validate <slug>
    python pipeline.py make <slug>
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNS_DIR = ROOT / "runs"
SRC = ROOT / "src"

STAGE_PYTHON = {
    "generation": ROOT / "generation-env" / "bin" / "python",
    "cad": ROOT / "cad-env" / "bin" / "python",
}

# Stage name -> (venv key, script path). Scripts may not exist yet;
# run_stage reports which milestone implements them.
STAGES = {
    "views": ("generation", SRC / "generation" / "gen_views.py"),
    "refine": ("generation", SRC / "generation" / "refine_views.py"),
    "analyze": ("cad", SRC / "analysis" / "extract.py"),
    "cad": ("cad", SRC / "cad" / "build_model.py"),
    "validate": ("cad", SRC / "analysis" / "validate.py"),
}
STAGE_MILESTONE = {"analyze": "M3", "cad": "M4", "validate": "M4"}


def run_stage(name: str, run_dir: Path) -> None:
    venv_key, script = STAGES[name]
    if not script.exists():
        milestone = STAGE_MILESTONE.get(name, "a later milestone")
        sys.exit(f"error: stage '{name}' is not implemented yet (scheduled for {milestone})")
    python = STAGE_PYTHON[venv_key]
    if not python.exists():
        sys.exit(f"error: stage interpreter not found: {python}")
    print(f"[{name}] {python.name if python.name != 'python' else python} {script.relative_to(ROOT)} {run_dir.relative_to(ROOT)}")
    subprocess.run([str(python), str(script), str(run_dir)], check=True)


def resolve_run(slug: str) -> Path:
    path = RUNS_DIR / slug
    if not path.is_dir():
        sys.exit(f"error: run '{slug}' not found; create it with: pipeline.py new {slug} \"<prompt>\"")
    return path


def cmd_new(args: argparse.Namespace) -> None:
    path = RUNS_DIR / args.slug
    if path.exists():
        sys.exit(f"error: run '{args.slug}' already exists at {path}")
    for sub in ("views", "alpha", "out"):
        (path / sub).mkdir(parents=True)
    (path / "prompt.txt").write_text(args.prompt.rstrip("\n") + "\n")
    print(f"created run '{args.slug}' at {path.relative_to(ROOT)}/")


def cmd_direct(args: argparse.Namespace) -> None:
    """Scaffold a run for the research-driven direct CAD path.

    Stages: research.md (sourced dimensions) -> params.yaml (provenance)
    -> build_model.py (build123d) -> out/ (STEP/STL + renders).
    """
    path = RUNS_DIR / args.slug
    if path.exists():
        sys.exit(f"error: run '{args.slug}' already exists at {path}")
    (path / "out").mkdir(parents=True)
    (ROOT / "parts").mkdir(exist_ok=True)
    (path / "prompt.txt").write_text(args.prompt.rstrip("\n") + "\n")
    (path / "research.md").write_text(
        f"# Research: {args.slug}\n\n"
        f"Functional description: {args.prompt}\n\n"
        "## Findings (every dimension needs a source)\n\n"
    )
    (path / "params.yaml").write_text(
        "# Named parameters, units, provenance comments referencing research.md.\n"
    )
    print(f"created direct run '{args.slug}' at {path.relative_to(ROOT)}/")


def cmd_stage(args: argparse.Namespace) -> None:
    run_stage(args.command, resolve_run(args.slug))


def cmd_make(args: argparse.Namespace) -> None:
    run_dir = resolve_run(args.slug)
    for name in STAGES:
        run_stage(name, run_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new", help="scaffold a run directory with a prompt")
    p_new.add_argument("slug")
    p_new.add_argument("prompt")
    p_new.set_defaults(func=cmd_new)

    p_direct = sub.add_parser("direct", help="scaffold a research-driven direct CAD run")
    p_direct.add_argument("slug")
    p_direct.add_argument("prompt")
    p_direct.set_defaults(func=cmd_direct)

    for name in STAGES:
        p = sub.add_parser(name, help=f"run the '{name}' stage")
        p.add_argument("slug")
        p.set_defaults(func=cmd_stage)

    p_make = sub.add_parser("make", help="run every implemented stage in order")
    p_make.add_argument("slug")
    p_make.set_defaults(func=cmd_make)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
