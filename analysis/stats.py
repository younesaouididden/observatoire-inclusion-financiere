"""Small, tested statistical helpers used across the analysis (no heavy dependencies)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def concentration_gini(resource: pd.Series, population: pd.Series) -> float:
    """Population-weighted Gini of a resource across territorial units (Lorenz curve vs population).

    0 = the resource is spread exactly like the population (same amount per inhabitant everywhere);
    1 = all of it sits in a unit with a negligible share of the population.
    Units are sorted by resource per inhabitant, then G = 1 - sum(dx * (y_i + y_{i-1})).
    """
    df = pd.DataFrame({"r": resource.astype(float), "p": population.astype(float)}).dropna()
    df = df[df["p"] > 0]
    df["ratio"] = df["r"] / df["p"]
    df = df.sort_values("ratio")
    x = np.concatenate([[0.0], df["p"].cumsum().to_numpy() / df["p"].sum()])
    y = np.concatenate([[0.0], df["r"].cumsum().to_numpy() / df["r"].sum()])
    return float(1.0 - np.sum(np.diff(x) * (y[1:] + y[:-1])))


def hhi(values: pd.Series) -> float:
    """Herfindahl-Hirschman index on shares, scaled 0-10,000."""
    s = values.astype(float).dropna()
    shares = s / s.sum() * 100
    return float((shares**2).sum())


def top_k_share(values: pd.Series, k: int = 3) -> float:
    """Share (0-1) held by the k largest units."""
    s = values.astype(float).dropna().sort_values(ascending=False)
    return float(s.head(k).sum() / s.sum())


def weighted_mean(x: pd.Series, w: pd.Series) -> float:
    m = x.notna() & w.notna()
    return float(np.average(x[m], weights=w[m]))


def weighted_cv(ratio: pd.Series, population: pd.Series) -> float:
    """Population-weighted coefficient of variation of a per-capita ratio."""
    m = ratio.notna() & population.notna()
    r, p = ratio[m].astype(float), population[m].astype(float)
    mu = np.average(r, weights=p)
    return float(np.sqrt(np.average((r - mu) ** 2, weights=p)) / mu)
