"""CLI for generating 44.1kHz / 24-bit Trance one-shot WAV samples."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.trance_oneshots import PRESETS, write_wav_24bit


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 44.1kHz / 24-bit one-shot WAV samples.")
    parser.add_argument(
        "--preset",
        choices=[*PRESETS.keys(), "all"],
        default="all",
        help="Preset to generate (default: all).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "dist" / "samples",
        help="Output root directory (default: dist/samples).",
    )
    args = parser.parse_args()

    targets = list(PRESETS.keys()) if args.preset == "all" else [args.preset]
    for name in targets:
        category, fn = PRESETS[name]
        audio = fn()
        out_path = args.out_dir / category / f"{name}.wav"
        write_wav_24bit(out_path, audio)
        print(f"Generated: {out_path}")


if __name__ == "__main__":
    main()
