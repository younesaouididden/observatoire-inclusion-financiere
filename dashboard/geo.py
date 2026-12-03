"""Map shapes for the dashboard: Moroccan regions (12) and provinces/prefectures (75), TopoJSON.

Source: npm package `morocco-map` 1.3.0 by Yousfi Saad (https://github.com/yousfiSaad/morocco-map),
licence ODbL 1.0, derived from OpenStreetMap (© OpenStreetMap contributors). Full national territory,
2015 administrative division (12 regions, 75 provinces and prefectures), same as RGPH 2024.

The raw files go to raw/morocco_map/ (pinned version, SHA-256 checked). The dashboard copies keep the
geometry unchanged and replace the properties with our keys (HCP codes) and French names, so that a
map visual can join them to the indicator tables on `region_code` / `province_code`.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import pandas as pd

from pipeline.geography import norm_key
from sources.base import PROCESSED_DIR, RAW_DIR, USER_AGENT

VERSION = "1.3.0"
BASE_URL = f"https://cdn.jsdelivr.net/npm/morocco-map@{VERSION}/data/"
FILES = {
    "regions.json": "fc0085ae21c390829f8c090282020d0ef3ef4215578498320e3a35e46bca0f76",
    "provinces.json": "ce1080e13c77e4a8b9b8ad682cb887b995afaa2f20a51f032bd1faa521fab694",
}
RAW = RAW_DIR / "morocco_map"
GEO_DIR = Path(__file__).resolve().parent / "geo"
MODEL = PROCESSED_DIR / "model"

# Province names that differ in spelling between the map and HCP (normalised keys: map -> HCP).
NAME_FIXES = {
    "MOHAMMEDIA": "MOHAMMADIA",
    "FQUIHBENSALEH": "FQUIHBENSALAH",
    "RHAMNA": "REHAMNA",
    "TAROUDANT": "TAROUDANNT",
    "ELKELAATESSRAGHNA": "ELKELAADESSRAGHNA",
}
ISO_FIXES = {"MA-RAB": "RABAT"}  # no French name in the map file


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, sha in FILES.items():
        path = RAW / name
        if not path.exists():
            # Not sources.base.fetch: its URL encoding turns the '@' of the pinned version into %40.
            req = urllib.request.Request(BASE_URL + name, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                path.write_bytes(resp.read())
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != sha:
            raise ValueError(f"{name}: SHA-256 {got} differs from the pinned version {VERSION}")


def _french_name(props: dict) -> str:
    # The `name` property holds the French, Tifinagh and Arabic names separated by spaces; the French
    # part comes first and is written in Latin script.
    words = []
    for w in str(props.get("name", "")).split(" "):
        if any("֐" <= ch <= "ࣿ" or "ⴰ" <= ch <= "⵿" for ch in w):
            break
        words.append(w)
    return " ".join(words)


def _rewrite(topo: dict, obj: str, keys: dict[str, dict]) -> dict:
    for g in topo["objects"][obj]["geometries"]:
        iso = g["id"]
        g["properties"] = keys[iso]
        g["id"] = keys[iso]["code"]
    return topo


def build() -> dict[str, pd.DataFrame]:
    """Write dashboard/geo/{regions,provinces}.topojson and return the ISO -> HCP code tables."""
    download()
    GEO_DIR.mkdir(exist_ok=True)
    dim_r = pd.read_parquet(MODEL / "dim_region.parquet")
    dim_p = pd.read_parquet(MODEL / "dim_province.parquet")

    regions = json.loads((RAW / "regions.json").read_text(encoding="utf-8"))
    rkeys = {}
    for g in regions["objects"]["regions"]["geometries"]:
        code = str(int(g["id"].split("-")[1]))  # MA-06 -> "6": ISO region numbers equal HCP region codes
        row = dim_r[dim_r["region_code"] == code]
        if len(row) != 1:
            raise ValueError(f"region {g['id']} has no HCP match")
        rkeys[g["id"]] = {"code": code, "name": row["region_name"].iloc[0], "iso": g["id"]}

    provinces = json.loads((RAW / "provinces.json").read_text(encoding="utf-8"))
    by_key = {norm_key(n): (c, n) for c, n in zip(dim_p["province_code"], dim_p["province_name"])}
    pkeys = {}
    for g in provinces["objects"]["provinces"]["geometries"]:
        key = ISO_FIXES.get(g["id"]) or norm_key(_french_name(g["properties"]))
        key = NAME_FIXES.get(key, key)
        if key not in by_key:
            raise ValueError(f"province {g['id']} ({key}) has no HCP match")
        code, name = by_key[key]
        pkeys[g["id"]] = {"code": code, "name": name, "iso": g["id"]}
    if len({v["code"] for v in pkeys.values()}) != len(dim_p):
        raise ValueError("the map does not cover the 75 HCP provinces one-to-one")

    for name, topo, obj, keys in [("regions", regions, "regions", rkeys), ("provinces", provinces, "provinces", pkeys)]:
        out = _rewrite(topo, obj, keys)
        (GEO_DIR / f"{name}.topojson").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")),
                                                   encoding="utf-8")
    return {
        "region_iso": pd.DataFrame([{"region_code": v["code"], "iso_code": k} for k, v in rkeys.items()]),
        "province_iso": pd.DataFrame([{"province_code": v["code"], "iso_code": k} for k, v in pkeys.items()]),
    }


if __name__ == "__main__":
    t = build()
    print({k: len(v) for k, v in t.items()})
