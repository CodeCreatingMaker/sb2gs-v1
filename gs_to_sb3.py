"""Build a GS project with the project compiler and restore SB3-only metadata."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from sb2gs.restore_layout import restore_layout  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="GS project directory")
    parser.add_argument("output", type=Path, help="output SB3 path")
    args = parser.parse_args()
    compiler = ROOT / "goboscript.exe"
    if not compiler.is_file():
        raise FileNotFoundError(f"compiler not found: {compiler}")
    subprocess.run([str(compiler), "build", str(args.project), "--output", str(args.output)], check=True)
    restore_layout(args.project, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
