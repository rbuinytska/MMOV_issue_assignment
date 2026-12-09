"""Convert a Colab notebook to a local copy and execute it from top to bottom.

Usage:
    python tools/run_notebook.py notebooks/MMOV_issue_assignment_v5.ipynb

Result: notebooks/executed/<name>_local.ipynb (with all outputs).
The working directory during execution is the project root, so relative paths work.
"""
import sys
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colab_to_local import ROOT, main as convert  # noqa: E402


def run(path: str) -> None:
    local = convert(path)
    nb = nbformat.read(local, as_version=4)
    ep = ExecutePreprocessor(timeout=-1, kernel_name="python3")
    out_dir = ROOT / "notebooks" / "executed"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / local.name
    try:
        ep.preprocess(nb, {"metadata": {"path": str(ROOT)}})
        print("Finished without errors.")
    finally:
        nbformat.write(nb, out)
        print("Executed notebook:", out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python tools/run_notebook.py <notebook.ipynb>")
    run(sys.argv[1])
