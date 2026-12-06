"""CLI for generating 44.1kHz / 24-bit one-shot WAV samples from presets or JSON recipes."""

from __future__ import annotations

import argparse
import inspect
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.trance_oneshots import GENERATORS, PRESETS, write_wav_24bit


def render_recipe(recipe_path: Path, out_dir: Path) -> Path:
    """Render a single JSON recipe file to a 44.1kHz / 24-bit WAV file."""
    data = json.loads(recipe_path.read_text(encoding="utf-8"))
    gen_name = data["generator"]
    if gen_name not in GENERATORS:
        raise ValueError(f"Unknown generator '{gen_name}' in {recipe_path}")

    fn = GENERATORS[gen_name]
    sig = inspect.signature(fn)
    raw_params = data.get("params", {})
    valid_params = {k: v for k, v in raw_params.items() if k in sig.parameters}
    if "sample_rate" in data and "sample_rate" in sig.parameters:
        valid_params["sample_rate"] = int(data["sample_rate"])

    audio = fn(**valid_params)
    category = data.get("category", "misc")
    name = data.get("name", recipe_path.stem)
    out_path = out_dir / category / f"{name}.wav"
    return write_wav_24bit(out_path, audio, sample_rate=int(data.get("sample_rate", 44100)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 44.1kHz / 24-bit one-shot WAV samples.")
    parser.add_argument(
        "--preset",
        choices=[*PRESETS.keys(), "all"],
        default=None,
        help="Built-in preset to generate (default: all if no recipe flags given).",
    )
    parser.add_argument(
        "--recipe",
        type=Path,
        default=None,
        help="Path to a single JSON recipe file.",
    )
    parser.add_argument(
        "--all-recipes",
        action="store_true",
        help="Render all JSON recipes under recipes/.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "dist" / "samples",
        help="Output root directory (default: dist/samples).",
    )
    args = parser.parse_args()

    if args.recipe is not None:
        out_path = render_recipe(args.recipe, args.out_dir)
        print(f"Generated (recipe): {out_path}")
        return

    if args.all_recipes:
        recipe_files = sorted((ROOT / "recipes").rglob("*.json"))
        if not recipe_files:
            print("No recipe JSON files found under recipes/.")
            return
        for rf in recipe_files:
            out_path = render_recipe(rf, args.out_dir)
            print(f"Generated (recipe): {out_path}")
        return

    preset_choice = args.preset or "all"
    targets = list(PRESETS.keys()) if preset_choice == "all" else [preset_choice]
    for name in targets:
        category, fn = PRESETS[name]
        audio = fn()
        out_path = args.out_dir / category / f"{name}.wav"
        write_wav_24bit(out_path, audio)
        print(f"Generated (preset): {out_path}")


if __name__ == "__main__":
    main()
