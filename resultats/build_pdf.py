"""Render a Markdown deliverable to a print-ready PDF (A4) with a headless Chromium browser (Edge or Chrome).

    python resultats/build_pdf.py resultats/phase4/note_de_synthese.md

Writes <name>.html (kept for review) and <name>.pdf next to the Markdown file.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from html import escape
from pathlib import Path

import markdown

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge", "google-chrome", "chromium", "chromium-browser",
]

CSS = """
@page { size: A4; margin: 18mm 18mm 16mm 18mm;
        @bottom-right { content: counter(page); } }
body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 10.2pt; line-height: 1.42;
       color: #191919; max-width: 175mm; margin: 0 auto; }
h1 { font-size: 18pt; line-height: 1.2; color: #0b3d6e; margin: 0 0 6pt; }
h1 + p { color: #555; font-size: 9.5pt; }
h2 { font-size: 13.5pt; color: #0b3d6e; border-bottom: 1.5pt solid #0b3d6e; padding-bottom: 2pt; margin-top: 16pt;
     break-after: avoid; }
h3 { font-size: 11pt; color: #191919; margin: 12pt 0 3pt; break-after: avoid; }
p, li { text-align: left; }
ul, ol { padding-left: 16pt; margin: 4pt 0; }
li { margin: 2pt 0; }
hr { border: none; border-top: 0.6pt solid #ccc; margin: 12pt 0; }
img { display: block; width: 74%; margin: 6pt auto 0; break-inside: avoid; }
p:has(> img) { break-inside: avoid; break-after: avoid; margin-bottom: 0; }
p:has(> img) + p { font-size: 8.5pt; color: #666; margin-top: 2pt; break-before: avoid; }
em { color: inherit; }
strong { color: #0b3d6e; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f2f2f2; padding: 0 2pt; }
.page-break { break-before: page; }
"""


def find_browser() -> str:
    for b in BROWSERS:
        if Path(b).exists() or shutil.which(b):
            return b
    raise SystemExit("No Edge/Chrome/Chromium found for PDF printing")


def main(md_path: str) -> None:
    src = Path(md_path).resolve()
    text = src.read_text(encoding="utf-8")
    # A horizontal rule right before a level-2 heading starts a new page (one section per page block).
    text = text.replace("\n---\n\n## ", '\n<div class="page-break"></div>\n\n## ')
    body = markdown.markdown(text, extensions=["extra", "sane_lists"])
    # PDF title (document properties): the first level-1 heading, else the file name.
    title = next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), src.stem)
    html = f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{escape(title)}</title>' \
           f"<style>{CSS}</style></head><body>{body}</body></html>"
    out_html = src.with_suffix(".html")
    out_html.write_text(html, encoding="utf-8")
    out_pdf = src.with_suffix(".pdf")
    out_pdf.unlink(missing_ok=True)
    # A throwaway profile keeps headless from handing the job to an already open browser window.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([find_browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", f"--print-to-pdf={out_pdf}", out_html.as_uri()],
                       check=True, capture_output=True, timeout=120)
        # The Windows launcher can return before the print job ends: wait for a complete file.
        for _ in range(120):
            if out_pdf.exists() and out_pdf.stat().st_size > 0 and out_pdf.read_bytes().rstrip().endswith(b"%%EOF"):
                break
            time.sleep(0.5)
    if not out_pdf.exists():
        raise SystemExit("The browser did not write the PDF")
    print(f"Wrote {out_pdf}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "resultats/phase4/note_de_synthese.md")
