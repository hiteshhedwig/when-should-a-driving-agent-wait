"""One-command offline replay of the study. No credentials or data downloads."""

import subprocess
import sys
import tempfile
from pathlib import Path


def replay():
    # Isolate generated files from the originals for byte-for-byte comparison.
    from shutil import copy2

    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as work:
        other = Path(work)
        (other / "study").mkdir()
        (other / "reports").mkdir()
        for pattern in (
            "*.py",
            "*.md",
            "study/*.sha256",
            "study/*.jsonl",
            "study/*_pairs.csv",
            "study/*_selection.csv",
            "reports/*.html",
        ):
            for f in root.glob(pattern):
                copy2(f, other / f.relative_to(root))
        for command in [
            ["-m", "unittest"],
            ["evaluate.py"],
            ["evaluate_shift.py"],
            ["tradeoffs.py"],
            ["audit.py"],
            ["observed.py"],
            ["calibrate.py"],
            ["build_explorer.py"],
            ["figure.py"],
            ["verify.py"],
        ]:
            subprocess.run([sys.executable, *command], cwd=other, check=True)
        print("The replay matched the archived analysis and explorer. Source files unchanged.")


if __name__ == "__main__":
    replay()
