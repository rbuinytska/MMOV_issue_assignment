"""Download the CPython issues file from Hugging Face into data/ (same layout as on Google Drive).

The notebook expects:  <project>/data/data/issues/python/cpython/0.parquet

The analysis (versions 2-5) was run on a file with
    md5 = 7352961d5a907a83eab3e49396c4f13c
The Hugging Face dataset is a living snapshot, so a fresh download can differ.
Safest option: copy 0.parquet from Google Drive (MyDrive/MMOV_issue_assignment/data/data/issues/python/cpython/).

Usage:
    python tools/download_data.py            # download only if the file is missing
    python tools/download_data.py --check    # only print md5 of the existing file
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ISSUES_FILE = DATA_DIR / "data" / "issues" / "python" / "cpython" / "0.parquet"
EXPECTED_MD5 = "7352961d5a907a83eab3e49396c4f13c"
REVISION = None  # put a Hugging Face commit hash here to pin the dataset version


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if "--check" not in sys.argv and not ISSUES_FILE.exists():
        from huggingface_hub import snapshot_download

        snapshot_download(
            "open-index/open-github-issues",
            repo_type="dataset",
            local_dir=str(DATA_DIR),
            allow_patterns="data/issues/python/cpython/*.parquet",
            revision=REVISION,
        )
    if not ISSUES_FILE.exists():
        sys.exit(f"File not found: {ISSUES_FILE}")
    got = md5(ISSUES_FILE)
    print("File:", ISSUES_FILE)
    print("md5 :", got)
    if got == EXPECTED_MD5:
        print("OK: same file as in the Colab analysis (results should match).")
    else:
        print("WARNING: different file than in the Colab analysis -> numbers may differ.")
        print("         Copy 0.parquet from Google Drive to reproduce the reported results.")


if __name__ == "__main__":
    main()
