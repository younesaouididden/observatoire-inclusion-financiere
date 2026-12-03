"""Helpers to read the BAM locality tables from text PDFs.

BAM prints numbers with spaces as thousands separators ("1 050 446 804"),
so splitting the text line on spaces is ambiguous. We read word positions
instead: numbers are right-aligned under their column header, so each
numeric word is assigned to the column whose header right edge is the
first one at or after the word's right edge.
"""

from __future__ import annotations

import re

NUM = re.compile(r"^-?\d+$")


def group_rows(words: list[dict], tol: float = 4.5) -> list[list[dict]]:
    """Group pdfplumber words into visual rows (sorted by x)."""
    rows: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["bottom"], w["x0"])):
        if rows and abs(rows[-1][0]["bottom"] - w["bottom"]) <= tol:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w["x0"]) for r in rows]


def split_row(row: list[dict], edges: list[float], gap: float = 6.0, max_dist: float = 30.0):
    """Split a row into (label words, list of column values or None).

    Numeric words closer than `gap` points are first joined into one number
    (thousands groups). Each number is then assigned to the column whose
    header right edge (`edges`, ascending) is nearest to the number's right
    edge. Numeric words left of the first column (the locality code) stay in
    the label. Raises ValueError on an ambiguous or out-of-range number.
    """
    label, groups = [], []
    first_left = edges[0] - 60
    for w in row:
        if not NUM.match(w["text"]) or w["x1"] < first_left:
            label.append(w["text"])
            continue
        if groups and w["x0"] - groups[-1][-1]["x1"] < gap:
            groups[-1].append(w)
        else:
            groups.append([w])
    values: list[int | None] = [None] * len(edges)
    for g in groups:
        right = g[-1]["x1"]
        j = min(range(len(edges)), key=lambda k: abs(edges[k] - right))
        if abs(edges[j] - right) > max_dist:
            raise ValueError(f"number {''.join(w['text'] for w in g)} at x1={right:.1f} far from any column")
        if values[j] is not None:
            raise ValueError(f"two numbers in column {j}: {values[j]} and {''.join(w['text'] for w in g)}")
        values[j] = int("".join(w["text"] for w in g))
    return label, values


def parse_label(label: list[str]) -> tuple[str | None, str]:
    """Split ['010', 'AGADIR'] into ('010', 'AGADIR'); code may be absent."""
    if label and re.fullmatch(r"\d{3}", label[0]):
        return label[0], " ".join(label[1:]).strip()
    return None, " ".join(label).strip()


def calibrate_edges(words: list[dict], header_edges: list[float], window: tuple[float, float] = (-4, 9)) -> list[float]:
    """Replace each header right edge by the most frequent right edge of the numbers below it.

    Numbers are right-aligned to the same x within a column (to ~0.5 pt),
    while the header word itself can sit a few points left of it.
    """
    from collections import Counter

    xs = [round(w["x1"]) for w in words if NUM.match(w["text"])]
    out = []
    for e in header_edges:
        near = Counter(x for x in xs if e + window[0] <= x <= e + window[1])
        out.append(float(near.most_common(1)[0][0]) if near else e)
    return out


def split_row_aligned(row: list[dict], edges: list[float], tol: float = 4.5, tol_prev: float = 1.2, gap: float = 4.0):
    """Like split_row, for tables where adjacent columns touch (gap between
    columns as small as between thousands groups).

    Each number ends exactly at its column edge. Reading right to left, a
    number is the token ending at the edge, extended leftwards with
    contiguous tokens while (a) the current leftmost group has 3 digits
    (only the leading group of a number may be shorter) and (b) the next
    token does not itself end on the previous column edge (within
    `tol_prev`). Bold aggregate rows are shifted by up to ~4 pt, hence the
    looser `tol` for the end token.
    """
    nums = [w for w in row if NUM.match(w["text"]) and w["x1"] > edges[0] - 60]
    label = [w["text"] for w in row if w not in nums]
    values: list[int | None] = [None] * len(edges)
    i = len(nums) - 1
    for j in range(len(edges) - 1, -1, -1):
        if i < 0:
            break
        w = nums[i]
        if abs(w["x1"] - edges[j]) > tol:
            if w["x1"] > edges[j] + tol:
                raise ValueError(f"token {w['text']} at x1={w['x1']:.1f} right of column edge {edges[j]:.1f}")
            continue  # empty cell
        parts = [w]
        i -= 1
        while i >= 0 and len(parts[0]["text"]) == 3:
            prev = nums[i]
            if parts[0]["x0"] - prev["x1"] > gap:
                break
            if j > 0 and abs(prev["x1"] - edges[j - 1]) <= tol_prev:
                break
            parts.insert(0, prev)
            i -= 1
        values[j] = int("".join(p["text"] for p in parts))
    if i >= 0:
        raise ValueError(f"unassigned tokens: {[w['text'] for w in nums[: i + 1]]}")
    return label, values
