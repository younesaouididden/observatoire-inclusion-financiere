"""Determinants volet: weighted logistic regression of account ownership on Global Findex 2025 (Morocco).

Data: World Bank Global Findex 2025 microdata, Morocco (MAR_2024_FINDEX_v02_M), 1,014 adults (15+),
fieldwork 2024. Value labels checked on the Microdata Library variable pages (catalog 7949):
female 1 = female / 2 = male; educ 1 primary or less / 2 secondary / 3 tertiary; emp_in 1 in the
workforce / 2 out; urbanicity 1 rural / 2 urban; con1, fin46, fin11a-f 1 = yes / 2 = no / 3-4 dk, refused;
inc_q = within-economy income quintile 1 (poorest) to 5.

Method: pseudo-maximum likelihood logit with the survey weight `wgt` (normalised to mean 1) as variance
weights and heteroskedasticity-robust (HC1) standard errors. The public file has no strata or PSU, so
standard errors ignore the design effect and are probably too small: read p-values with a margin.
Average marginal effects (AME) are weighted averages of finite differences in predicted probability,
with percentile CIs from a weighted bootstrap of respondents.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from sklearn.metrics import roc_auc_score

from sources.base import PROCESSED_DIR

FINDEX = PROCESSED_DIR / "findex.parquet"

BASE_FORMULA = ("account ~ woman + C(age_group, Treatment('25-34')) + C(education, Treatment('primary_or_less'))"
                " + C(income_q, Treatment('Q1_poorest')) + out_of_workforce + rural")
CHANNEL_TERMS = " + internet + mobile_phone + has_id"

REASONS = {"fin11a": "Institutions financières trop éloignées", "fin11b": "Services trop chers",
           "fin11c": "Pas les documents nécessaires", "fin11d": "Pas assez d'argent",
           "fin11e": "Un membre de la famille a déjà un compte", "fin11f": "Pas confiance dans les institutions"}


def load() -> pd.DataFrame:
    """Recode the Findex extract into analysis variables (English names, 0/1 dummies)."""
    f = pd.read_parquet(FINDEX)
    d = pd.DataFrame({
        "account": f["account"].astype(int),
        "account_fin": f["account_fin"].astype(int),
        "w": f["wgt"] / f["wgt"].mean(),
        "woman": (f["female"] == 1).astype(int),
        "age": f["age"],
        "age_group": pd.cut(f["age"], [14, 24, 34, 49, 120], labels=["15-24", "25-34", "35-49", "50+"]).astype(str),
        "education": f["educ"].map({1: "primary_or_less", 2: "secondary", 3: "tertiary"}),
        "income_q": f["inc_q"].map({1: "Q1_poorest", 2: "Q2", 3: "Q3", 4: "Q4", 5: "Q5_richest"}),
        "out_of_workforce": (f["emp_in"] == 2).astype(int),
        "rural": (f["urbanicity"] == 1).astype(int),
        "internet": f["internet_use"].astype(int),
        "mobile_phone": (f["con1"] == 1).astype(int),
        "has_id": (f["fin46"] == 1).astype(int),
    })
    for c in REASONS:
        d[c] = f[c].map({1: 1, 2: 0})  # dk / refused / not asked -> NaN
    return d


def weighted_rate(d: pd.DataFrame, by: str | None = None, y: str = "account") -> pd.DataFrame:
    """Weighted share (%) of `y` overall or by group, with unweighted n."""
    g = d.groupby(by) if by else d.assign(_all="Ensemble").groupby("_all")
    return g.apply(lambda x: pd.Series({"rate_pct": np.average(x[y], weights=x["w"]) * 100, "n": len(x)}),
                   include_groups=False)


def fit(d: pd.DataFrame, formula: str = BASE_FORMULA, weighted: bool = True):
    data = d.dropna(subset=["education"])
    kw = {"var_weights": data["w"]} if weighted else {}
    return smf.glm(formula, data=data, family=sm.families.Binomial(), **kw).fit(cov_type="HC1")


def _contrasts(d: pd.DataFrame) -> dict[str, tuple[str, object, object]]:
    """AME definitions: label -> (variable, value 'from', value 'to')."""
    c = {"Femme (vs homme)": ("woman", 0, 1), "Rural (vs urbain)": ("rural", 0, 1),
         "Hors population active": ("out_of_workforce", 0, 1)}
    for a in ["15-24", "35-49", "50+"]:
        c[f"Âge {a} (vs 25-34)"] = ("age_group", "25-34", a)
    for e, lab in [("secondary", "secondaire"), ("tertiary", "supérieur")]:
        c[f"Éducation {lab} (vs primaire ou moins)"] = ("education", "primary_or_less", e)
    for q in ["Q2", "Q3", "Q4", "Q5_richest"]:
        c[f"Revenu {q[:2]} (vs Q1, 20 % les plus pauvres)"] = ("income_q", "Q1_poorest", q)
    for v, lab in [("internet", "Utilise Internet"), ("mobile_phone", "A un téléphone mobile"),
                   ("has_id", "A une pièce d'identité")]:
        if v in d:
            c[lab] = (v, 0, 1)
    return c


def ame(res, d: pd.DataFrame) -> pd.Series:
    """Weighted average marginal effects (percentage points) by finite difference."""
    data = d.dropna(subset=["education"])
    out = {}
    for label, (var, a, b) in _contrasts(d).items():
        if var not in res.model.exog_names and not any(var in n for n in res.model.exog_names):
            continue
        p0 = res.predict(data.assign(**{var: a}))
        p1 = res.predict(data.assign(**{var: b}))
        out[label] = np.average(p1 - p0, weights=data["w"]) * 100
    return pd.Series(out, name="ame_pts")


def ame_bootstrap(d: pd.DataFrame, formula: str = BASE_FORMULA, reps: int = 500, seed: int = 42) -> pd.DataFrame:
    """AME with 95 % percentile CI from resampling respondents (weights kept)."""
    rng = np.random.default_rng(seed)
    point = ame(fit(d, formula), d)
    draws = []
    for _ in range(reps):
        s = d.iloc[rng.integers(0, len(d), len(d))].reset_index(drop=True)
        try:
            draws.append(ame(fit(s, formula), s))
        except Exception:  # rare separation in a resample
            continue
    B = pd.DataFrame(draws)
    return pd.DataFrame({"ame_pts": point, "ci_low": B.quantile(0.025), "ci_high": B.quantile(0.975),
                         "share_draws_same_sign": (np.sign(B) == np.sign(point)).mean(), "reps": len(B)})


def fit_summary(res, d: pd.DataFrame) -> dict:
    data = d.dropna(subset=["education"])
    p = res.predict(data)
    null = smf.glm("account ~ 1", data=data, family=sm.families.Binomial(), var_weights=data["w"]).fit()
    return {"n": int(res.nobs), "pseudo_r2_mcfadden": 1 - res.llf / null.llf,
            "auc_weighted": roc_auc_score(data["account"], p, sample_weight=data["w"])}


def odds_ratios(res) -> pd.DataFrame:
    ci = res.conf_int()
    return pd.DataFrame({"odds_ratio": np.exp(res.params), "ci_low": np.exp(ci[0]), "ci_high": np.exp(ci[1]),
                         "p_value": res.pvalues}).drop(index="Intercept")


def reasons_unbanked(d: pd.DataFrame) -> pd.DataFrame:
    """Weighted share (%) citing each reason, among adults without an account at a financial institution."""
    u = d[d["account_fin"] == 0]
    rows = []
    for c, lab in REASONS.items():
        x = u.dropna(subset=[c])
        row = {"raison": lab, "all": np.average(x[c], weights=x["w"]) * 100, "n": len(x)}
        for sex, v in [("women", 1), ("men", 0)]:
            s = x[x["woman"] == v]
            row[sex] = np.average(s[c], weights=s["w"]) * 100
        rows.append(row)
    return pd.DataFrame(rows).set_index("raison").sort_values("all", ascending=False)


# --- Women out of the workforce (target group of recommendation 2) --------------------------------

GROUPS = {(0, 0): "Hommes actifs", (0, 1): "Hommes hors population active",
          (1, 0): "Femmes actives", (1, 1): "Femmes hors population active"}


def _group_table(s: pd.DataFrame) -> pd.DataFrame:
    unbanked = 1 - s["account"]
    rows = {}
    for (wo, oow), lab in GROUPS.items():
        g = s[(s["woman"] == wo) & (s["out_of_workforce"] == oow)]
        rows[lab] = {"rate_pct": np.average(g["account"], weights=g["w"]) * 100,
                     "share_adults_pct": g["w"].sum() / s["w"].sum() * 100,
                     "share_unbanked_pct": (g["w"] * (1 - g["account"])).sum() / (s["w"] * unbanked).sum() * 100}
    return pd.DataFrame(rows).T


def group_profile(d: pd.DataFrame, reps: int = 500, seed: int = 11) -> pd.DataFrame:
    """Account rate, share of adults and share of adults without an account, by sex x activity (weighted).

    95 % percentile CIs from resampling respondents. Says where the unbanked are, not why.
    """
    rng = np.random.default_rng(seed)
    point = _group_table(d)
    draws = [_group_table(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(reps)]
    B = pd.concat(draws, keys=range(reps))
    out = point.copy()
    for c in point.columns:
        q = B[c].groupby(level=1).quantile([0.025, 0.975]).unstack()
        out[f"{c}_ci_low"], out[f"{c}_ci_high"] = q[0.025], q[0.975]
    out["n"] = [int(((d["woman"] == wo) & (d["out_of_workforce"] == oow)).sum()) for wo, oow in GROUPS]
    return out


INTERACTION_FORMULA = BASE_FORMULA.replace("woman + ", "woman * out_of_workforce + ").replace(
    " + out_of_workforce + rural", " + rural")


def _gender_ame_by_activity(res, data: pd.DataFrame) -> pd.Series:
    out = {}
    for oow, lab in [(0, "actifs"), (1, "hors population active")]:
        s = data[data["out_of_workforce"] == oow]
        diff = res.predict(s.assign(woman=1)) - res.predict(s.assign(woman=0))
        out[f"Femme (vs homme), {lab}"] = np.average(diff, weights=s["w"]) * 100
    return pd.Series(out)


def gender_by_activity(d: pd.DataFrame, reps: int = 500, seed: int = 13) -> tuple[pd.DataFrame, dict]:
    """Logit with a woman x out-of-workforce interaction: gender AME among the active and the inactive.

    Returns the AMEs with bootstrap CIs, and the interaction coefficient with its HC1 p-value: does the
    gender gap differ between people in and out of the workforce, all else equal?
    """
    data = d.dropna(subset=["education"])
    res = fit(d, INTERACTION_FORMULA)
    point = _gender_ame_by_activity(res, data)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(reps):
        s = d.iloc[rng.integers(0, len(d), len(d))].reset_index(drop=True)
        try:
            draws.append(_gender_ame_by_activity(fit(s, INTERACTION_FORMULA), s.dropna(subset=["education"])))
        except Exception:  # rare separation in a resample
            continue
    B = pd.DataFrame(draws)
    table = pd.DataFrame({"ame_pts": point, "ci_low": B.quantile(0.025), "ci_high": B.quantile(0.975), "reps": len(B)})
    term = "woman:out_of_workforce"
    test = {"interaction_coef": float(res.params[term]), "interaction_odds_ratio": float(np.exp(res.params[term])),
            "interaction_p_value": float(res.pvalues[term])}
    return table, test
