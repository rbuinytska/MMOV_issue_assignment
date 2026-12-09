"""Make a local copy of a Google Colab notebook so it runs on this computer.

What it changes (only in code cells, the original file stays untouched):
  - comments out `from google.colab import ...` and `drive.mount(...)`
  - comments out shell installs (`!pip ...`, `%pip ...`) -> use requirements.txt instead
  - replaces the Google Drive project path with the local project folder

Usage:
    python tools/colab_to_local.py notebooks/MMOV_issue_assignment_v5.ipynb
    -> writes notebooks/MMOV_issue_assignment_v5_local.ipynb
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRIVE_PATHS = [
    "/content/drive/MyDrive/MMOV_issue_assignment",
    "/content/drive/My Drive/MMOV_issue_assignment",
]

COMMENT_PATTERNS = [
    re.compile(r"^\s*from\s+google\.colab\s+import"),
    re.compile(r"^\s*import\s+google\.colab"),
    re.compile(r"^\s*drive\.mount\("),
    re.compile(r"^\s*[!%]\s*pip\b"),
]


def convert_source(src: str) -> tuple[str, int]:
    changes = 0
    out_lines = []
    for line in src.splitlines(keepends=True):
        new = line
        for p in DRIVE_PATHS:
            if p in new:
                new = new.replace(p, ROOT.as_posix())
        if any(pat.search(new) for pat in COMMENT_PATTERNS):
            indent = re.match(r"^\s*", new).group(0)
            new = f"{indent}# [local] {new.lstrip()}"
            # keep the block valid if the commented line was the only one in an if/for body
            if new.rstrip().endswith(":") is False and indent:
                new = new.rstrip("\n") + "\n" + f"{indent}pass\n"
        if new != line:
            changes += 1
        out_lines.append(new)
    return "".join(out_lines), changes


def main(path: str) -> Path:
    src_path = Path(path)
    nb = json.loads(src_path.read_text(encoding="utf-8"))
    total = 0
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        text = "".join(source) if isinstance(source, list) else source
        new_text, n = convert_source(text)
        total += n
        cell["source"] = new_text
        cell["outputs"] = []
        cell["execution_count"] = None
    out = src_path.with_name(src_path.stem + "_local.ipynb")
    out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Changed lines: {total}")
    print(f"Local project folder: {ROOT}")
    print(f"Written: {out}")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python tools/colab_to_local.py <notebook.ipynb>")
    main(sys.argv[1])
