"""Shared by the analyses of Tables 3-5 and Section 5.4: long-format campaign CSVs to one row per run, and intervals."""
import numpy as np
import pandas as pd
from scipy import stats

ALGOS = (('hungarian', 'Hungarian'), ('cbba', 'CBBA'), ('grape', 'GRAPE'))   # paper order
BOOL = {'True': 1, 'False': 0, 'true': 1, 'false': 0}


def wide(path, keys):
    """One row per run; keys stay strings, metrics become numbers where possible."""
    d = pd.read_csv(path, dtype=str, keep_default_na=False)
    w = d.pivot_table(index=keys, columns='metric_name', values='value', aggfunc='first').reset_index()
    for c in w.columns:
        if c not in keys:
            values = w[c].replace(BOOL).replace({'None': np.nan, '': np.nan})
            converted = pd.to_numeric(values, errors='coerce')
            w[c] = converted if converted.notna().sum() >= values.notna().sum() else w[c]
    return w


def t_ci(x, level=0.95):
    """Mean and t confidence interval of the mean."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return (float(x.mean()) if len(x) else np.nan), np.nan, np.nan
    half = stats.t.ppf(0.5 + level / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(x.mean()), float(x.mean() - half), float(x.mean() + half)


def ratio_of_means_ci(a, b, n_boot=10000, seed=0, level=0.95):
    """mean(a) / mean(b) for paired samples, with a paired percentile bootstrap interval over the pairs."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    keep = ~(np.isnan(a) | np.isnan(b))
    a, b = a[keep], b[keep]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), size=(n_boot, len(a)))
    boot = a[idx].mean(axis=1) / b[idx].mean(axis=1)
    lo, hi = np.percentile(boot, [50 - level * 50, 50 + level * 50])
    return float(a.mean() / b.mean()), float(lo), float(hi), int(len(a))
