from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run_step(script: Path) -> None:
    print(f"=== Running {script.relative_to(ROOT)} ===")
    subprocess.run([sys.executable, str(script)], check=True)


def main() -> None:
    run_step(ROOT / "ml" / "src" / "crop_recommender" / "train.py")
    run_step(ROOT / "ml" / "src" / "price_forecaster" / "train.py")
    print("=== All ML artifacts & evaluation reports generated ===")


if __name__ == "__main__":
    main()

