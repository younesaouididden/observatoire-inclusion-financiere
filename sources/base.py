"""Common interface for every data source.

Each source module exposes a subclass of `Source` with three steps:
- download(): fetch raw files into raw/<source_id>/ (never modified afterwards)
- extract(): parse raw files into a tidy pandas DataFrame
- validate(df): run automatic quality checks, raise on failure

Every download is logged in raw/<source_id>/manifest.json with URL, date,
size and SHA-256, so the provenance of each figure can be traced back.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

USER_AGENT = "observatoire-inclusion-financiere/0.1 (research pipeline)"


@dataclass
class RawFile:
    url: str
    filename: str
    period: str | None = None  # e.g. "2025-12"


def safe_url(url: str) -> str:
    """Percent-encode spaces and accents in a URL path (BAM file names contain both).

    Already-encoded sequences (%20, %C3...) are kept as they are.
    """
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(parts.path, safe="/%+'(),")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))


def fetch(url: str, retries: int = 4, backoff: float = 5.0) -> bytes:
    """GET with retries: bkam.ma sometimes resets connections (WinError 10054)."""
    req = urllib.request.Request(safe_url(url), headers={"User-Agent": USER_AGENT})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read()
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == retries - 1:
                raise
            time.sleep(backoff * 2**attempt)
    raise RuntimeError("unreachable")


def _read_manifest(path: Path) -> dict:
    """Read a manifest; tolerate an empty file and legacy cp1252 files."""
    if not path.exists():
        return {}
    raw = path.read_bytes()
    if not raw.strip():
        return {}
    try:
        return json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return json.loads(raw.decode("cp1252"))


def _write_manifest(path: Path, manifest: dict) -> None:
    """Write atomically in UTF-8 (the Windows default cp1252 crashed on some file names)."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


class ValidationError(Exception):
    """Raised when a quality check fails."""


class Source:
    source_id: str = ""
    licence: str = ""
    attribution: str = ""

    @property
    def raw_dir(self) -> Path:
        return RAW_DIR / self.source_id

    def files(self) -> list[RawFile]:
        """List of raw files this source needs."""
        raise NotImplementedError

    def download(self, overwrite: bool = False, pause: float = 1.0) -> list[Path]:
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = self.raw_dir / "manifest.json"
        manifest = _read_manifest(manifest_path)
        paths = []
        for f in self.files():
            target = self.raw_dir / f.filename
            if target.exists() and not overwrite:
                if f.filename not in manifest:  # rebuild a lost entry from the file itself
                    data = target.read_bytes()
                    manifest[f.filename] = {
                        "url": f.url,
                        "period": f.period,
                        "downloaded_at": dt.datetime.fromtimestamp(
                            target.stat().st_mtime, dt.timezone.utc
                        ).isoformat(timespec="seconds"),
                        "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "note": "entry rebuilt from file mtime",
                    }
                    _write_manifest(manifest_path, manifest)
                paths.append(target)
                continue
            data = fetch(f.url)
            target.write_bytes(data)
            manifest[f.filename] = {
                "url": f.url,
                "period": f.period,
                "downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            _write_manifest(manifest_path, manifest)
            paths.append(target)
            time.sleep(pause)  # be polite with public servers
        return paths

    def extract(self) -> pd.DataFrame:
        raise NotImplementedError

    def validate(self, df: pd.DataFrame) -> None:
        raise NotImplementedError

    def run(self) -> pd.DataFrame:
        self.download()
        df = self.extract()
        self.validate(df)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        df.to_parquet(PROCESSED_DIR / f"{self.source_id}.parquet", index=False)
        return df
