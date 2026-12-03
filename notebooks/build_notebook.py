"""Turn a percent-format script (# %% cells) into a notebook and execute it.

    python notebooks/build_notebook.py notebooks/03_analyse.py

The .py file is the source under review (readable diffs); the executed .ipynb is the deliverable.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]


def to_notebook(src: Path) -> nbformat.NotebookNode:
    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    for block in re.split(r"^# %%", src.read_text(encoding="utf-8"), flags=re.M)[1:]:
        header, _, body = block.partition("\n")
        if header.strip() == "[markdown]":
            text = "\n".join(line[2:] if line.startswith("# ") else line.lstrip("#") for line in body.strip().splitlines())
            nb.cells.append(nbformat.v4.new_markdown_cell(text))
        else:
            nb.cells.append(nbformat.v4.new_code_cell(body.strip()))
    return nb


def main(path: str) -> None:
    src = Path(path).resolve()
    nb = to_notebook(src)
    # Run from the repo root so `analysis`, `sources` and `pipeline` import without installation.
    ExecutePreprocessor(timeout=1800, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(ROOT)}})
    out = src.with_suffix(".ipynb")
    nbformat.write(nb, out)
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "notebooks/03_analyse.py")
