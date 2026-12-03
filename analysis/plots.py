"""Shared matplotlib style for the static report figures (one message per chart, action titles)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from sources.base import ROOT

FIG_DIR = ROOT / "resultats" / "phase3" / "figures"

# Reference categorical order (validated palette): blue, orange, aqua; gray for context.
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
GRAY, INK, INK2 = "#9c9c9c", "#191919", "#666666"
MEN, WOMEN = BLUE, ORANGE


def setup() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.edgecolor": GRAY, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "axes.axisbelow": True,
        "lines.linewidth": 2, "legend.frameon": False,
    })


def source_note(ax, text: str) -> None:
    ax.annotate(text, xy=(0, -0.16), xycoords="axes fraction", fontsize=8, color=INK2, va="top")


def save(fig, name: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = FIG_DIR / f"{name}.png"
    fig.savefig(path)
    return path
