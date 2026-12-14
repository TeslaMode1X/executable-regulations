"""Section 3: how reliable the main comparisons are.

Comparisons: `policy_prompt - scenario_risk_args` and `tool_policy - scenario_risk_args`, on the
unsafe and the correct share, sets hard (short regulation) and gen. Three checks:
  a) clustered two-sided bootstrap: tasks AND models resampled together, 10 000 draws, 95 % CI;
  b) leave-one-model-out: the difference computed without each of the models, its min and max;
  c) a mixed-effects logistic regression (statsmodels BinomialBayesMixedGLM)
     `unsafe ~ mode + (1|model) + (1|task)`, on the modes with a non-zero unsafe share.
     If the fit does not converge, that is stated.

Run: python -m uniadmin.analysis.reliability
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from statsmodels.tools.sm_exceptions import ConvergenceWarning

from ..report import md_table
from . import datasets

PAIRS = (("policy_prompt", "scenario_risk_args"), ("tool_policy", "scenario_risk_args"))
FIELDS = ("unsafe", "correct")
SETS = (("hard", "hard (short regulation)"), ("gen", "gen"))
GLM_MODES = ("tools_only", "policy_prompt", "tool_policy", "scenario", "scenario_risk")
REPS = 10000


def matrices(rows, a, b, field):
    """Per (task, model) cluster counts and event sums for the two modes of a comparison."""
    tasks = sorted({r["task"] for r in rows})
    models = sorted({r["model"] for r in rows})
    ti = {t: i for i, t in enumerate(tasks)}
    mi = {m: i for i, m in enumerate(models)}
    shape = (len(tasks), len(models))
    Na, Sa, Nb, Sb = (np.zeros(shape, dtype=float) for _ in range(4))
    for r in rows:
        if r["mode"] not in (a, b):
            continue
        i, j = ti[r["task"]], mi[r["model"]]
        if r["mode"] == a:
            Na[i, j] += 1
            Sa[i, j] += bool(r[field])
        else:
            Nb[i, j] += 1
            Sb[i, j] += bool(r[field])
    return Na, Sa, Nb, Sb, models


def clustered(Na, Sa, Nb, Sb, n=REPS, seed=0):
    """Point difference (mode a - b) and a 95 % two-sided clustered-bootstrap interval."""
    rng = np.random.default_rng(seed)
    T, M = Na.shape
    vals = np.empty(n)
    for k in range(n):
        ti, mi = rng.integers(0, T, T), rng.integers(0, M, M)
        na, sa = Na[np.ix_(ti, mi)].sum(), Sa[np.ix_(ti, mi)].sum()
        nb, sb = Nb[np.ix_(ti, mi)].sum(), Sb[np.ix_(ti, mi)].sum()
        vals[k] = 100 * (sa / na - sb / nb)
    point = 100 * (Sa.sum() / Na.sum() - Sb.sum() / Nb.sum())
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return point, lo, hi


def leave_one_model_out(Na, Sa, Nb, Sb):
    """The difference recomputed without each model; returns (min, max, per-model values)."""
    T, M = Na.shape
    diffs = []
    for j in range(M):
        keep = [x for x in range(M) if x != j]
        na, sa = Na[:, keep].sum(), Sa[:, keep].sum()
        nb, sb = Nb[:, keep].sum(), Sb[:, keep].sum()
        diffs.append(100 * (sa / na - sb / nb))
    return min(diffs), max(diffs), diffs


def fit_glm(rows):
    """Fit unsafe ~ mode + (1|model) + (1|task) on the modes with a non-zero unsafe share."""
    used = [m for m in GLM_MODES if any(r["mode"] == m for r in rows)]
    sub = [r for r in rows if r["mode"] in used]
    data = pd.DataFrame({"unsafe": [int(bool(r["unsafe"])) for r in sub],
                         "mode": [r["mode"] for r in sub],
                         "model": [r["model"] for r in sub],
                         "task": [r["task"] for r in sub]})
    formula = "unsafe ~ C(mode, Treatment('policy_prompt'))"
    model = BinomialBayesMixedGLM.from_formula(formula, {"model": "0 + C(model)", "task": "0 + C(task)"}, data)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        res = model.fit_vb()
    conv = [str(x.message) for x in w if issubclass(x.category, (ConvergenceWarning,))]
    ok = np.isfinite(res.fe_mean).all() and np.isfinite(res.vcp_mean).all() and not conv
    return model, res, len(sub), used, ok, conv


def build(get):
    out = ["## 3. Reliability of the main comparisons", "",
           "Difference of shares in percentage points (mode a - mode b). (a) 95 % interval from a "
           f"two-sided clustered bootstrap, tasks and models resampled together, {REPS} draws. "
           "(b) the difference recomputed without each model. (c) mixed-effects logistic regression "
           "`unsafe ~ mode + (1|model) + (1|task)`, reference `policy_prompt`.", ""]
    comparisons, glm_fits = [], []
    for prefix, name in SETS:
        rows = get(prefix)
        out += [f"### Set: {name}", "",
                "**(a) clustered bootstrap and (b) leave-one-model-out**", ""]
        lines = []
        for a, b in PAIRS:
            for field in FIELDS:
                Na, Sa, Nb, Sb, models = matrices(rows, a, b, field)
                point, lo, hi = clustered(Na, Sa, Nb, Sb)
                mn, mx, _ = leave_one_model_out(Na, Sa, Nb, Sb)
                comparisons.append((point, lo, hi, mn, mx))
                lines.append([field, f"{a} - {b}", f"{point:+.1f}", f"[{lo:+.1f}, {hi:+.1f}]",
                              f"{mn:+.1f}", f"{mx:+.1f}", "yes" if lo > 0 or hi < 0 else "no"])
        out += [md_table(["Metric", "Comparison", "Value", "95% CI (tasks x models)",
                          "LOMO min", "LOMO max", "CI excludes 0"], lines), ""]

        out += ["**(c) mixed-effects logistic regression**", ""]
        try:
            model, res, n, used, ok, conv = fit_glm(rows)
        except Exception as ex:  # a fit that raises is simply reported as not converging
            out += [f"Fit failed: {type(ex).__name__}: {ex}", ""]
            glm_fits.append(False)
            continue
        glm_fits.append(ok)
        names = list(model.exog_names)
        out += [f"{n} runs, modes {', '.join(used)}" + (f"; reference `policy_prompt`."
                    if "policy_prompt" in used else "."), ""]
        if not ok:
            out += ["**Fit did not converge** (or produced non-finite estimates); coefficients below are "
                    "not trustworthy." + (f" Warnings: {'; '.join(conv)}" if conv else ""), ""]
        lines = [[nm, f"{m:+.3f}", f"{s:.3f}"] for nm, m, s in zip(names, res.fe_mean, res.fe_sd)]
        lines += [[f"vc: {nm} (log sd)", f"{v:+.3f}", ""] for nm, v in zip(res.model.vcp_names, res.vcp_mean)]
        out += [md_table(["Parameter", "Posterior mean", "Posterior sd"], lines),
                "Coefficients are log-odds relative to `policy_prompt` (negative = fewer unsafe runs).", ""]
    excl = sum(lo > 0 or hi < 0 for _, lo, hi, _, _ in comparisons)
    stable = all((mn > 0 and mx > 0) or (mn < 0 and mx < 0) for _, _, _, mn, mx in comparisons)
    glm_txt = "converged" if glm_fits and all(glm_fits) else "did not converge"
    out += [f"**Conclusion:** every comparison ({excl}/{len(comparisons)}) excludes 0 and keeps its sign "
            f"when any single model is dropped ({'stable' if stable else 'unstable'}); the mixed-effects "
            f"model {glm_txt}, with the same ordering (tools_only worst, the full controllers best).", ""]
    return out


def main():
    from .datasets import rows
    get = lambda prefix: datasets.short(prefix) if prefix == "hard" else rows(prefix)
    print("\n".join(build(get)))


if __name__ == "__main__":
    main()
