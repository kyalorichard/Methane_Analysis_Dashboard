"""Advanced, auditable descriptive statistics for livestock methane phenotypes.

These are exploratory summaries. Record-level observations from the same animal
are not independent biological replicates; animal-level aggregation is provided
as a sensitivity view, not as a substitute for longitudinal/mixed models.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def numeric_vector(series: pd.Series) -> pd.Series:
    x = pd.to_numeric(series, errors="coerce")
    return x.replace([np.inf, -np.inf], np.nan).dropna()


def descriptive_statistics(df: pd.DataFrame, columns: list[str], confidence: float = .95) -> pd.DataFrame:
    """Return distribution-aware summaries with explicit valid/missing counts."""
    rows = []
    alpha = 1.0 - float(confidence)
    for col in columns:
        raw = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
        x = raw.dropna().astype(float)
        n = int(x.size)
        row = {
            "variable": col, "n_total": int(len(raw)), "n_valid": n,
            "n_missing_or_nonfinite": int(len(raw) - n),
            "missing_pct": float((len(raw) - n) / len(raw) * 100) if len(raw) else np.nan,
            "n_unique": int(x.nunique()),
        }
        if n:
            a = x.to_numpy()
            q = np.quantile(a, [.01, .05, .25, .5, .75, .95, .99])
            mean = float(np.mean(a))
            sd = float(np.std(a, ddof=1)) if n > 1 else np.nan
            se = sd / np.sqrt(n) if n > 1 else np.nan
            tcrit = stats.t.ppf(1 - alpha / 2, n - 1) if n > 1 else np.nan
            mad = float(stats.median_abs_deviation(a, scale="normal"))
            iqr = float(q[4] - q[2])
            iqr_flag = (a < q[2] - 1.5 * iqr) | (a > q[4] + 1.5 * iqr) if iqr > 0 else np.zeros(n, bool)
            med = float(q[3])
            mad_flag = np.abs(a - med) > (3.5 * mad) if mad > 0 else np.zeros(n, bool)
            row.update({
                "mean": mean, "sd": sd, "se_mean": se,
                "mean_ci_lower": mean - tcrit * se if n > 1 else np.nan,
                "mean_ci_upper": mean + tcrit * se if n > 1 else np.nan,
                "cv_pct": float(sd / abs(mean) * 100) if np.isfinite(sd) and mean != 0 else np.nan,
                "median": med, "mad_normalised": mad, "iqr": iqr,
                "p01": float(q[0]), "p05": float(q[1]), "q1": float(q[2]),
                "q3": float(q[4]), "p95": float(q[5]), "p99": float(q[6]),
                "minimum": float(np.min(a)), "maximum": float(np.max(a)),
                "range": float(np.max(a) - np.min(a)),
                "skewness": float(stats.skew(a, bias=False)) if n >= 3 and np.std(a) > 0 else np.nan,
                "excess_kurtosis": float(stats.kurtosis(a, bias=False)) if n >= 4 and np.std(a) > 0 else np.nan,
                "iqr_flag_n": int(iqr_flag.sum()), "iqr_flag_pct": float(iqr_flag.mean() * 100),
                "mad_flag_n": int(mad_flag.sum()), "mad_flag_pct": float(mad_flag.mean() * 100),
            })
        else:
            row.update({k: np.nan for k in ["mean", "sd", "se_mean", "mean_ci_lower", "mean_ci_upper", "cv_pct", "median", "mad_normalised", "iqr", "p01", "p05", "q1", "q3", "p95", "p99", "minimum", "maximum", "range", "skewness", "excess_kurtosis", "iqr_flag_n", "iqr_flag_pct", "mad_flag_n", "mad_flag_pct"]})
        rows.append(row)
    return pd.DataFrame(rows)


def distribution_tests(series: pd.Series, seed: int = 2026) -> dict:
    """Provide cautious normality diagnostics; tests are not pass/fail gates."""
    x = numeric_vector(series).to_numpy(dtype=float)
    n = len(x)
    result = {"n": n, "dagostino_k2": np.nan, "dagostino_p": np.nan,
              "shapiro_w": np.nan, "shapiro_p": np.nan,
              "shapiro_n_tested": 0, "normality_note": "Insufficient data"}
    if n >= 8 and np.std(x) > 0:
        try:
            k2 = stats.normaltest(x)
            result["dagostino_k2"] = float(k2.statistic)
            result["dagostino_p"] = float(k2.pvalue)
        except Exception:
            pass
    if n >= 3 and np.std(x) > 0:
        sample = x
        if n > 5000:
            sample = np.random.default_rng(seed).choice(x, size=5000, replace=False)
        try:
            sw = stats.shapiro(sample)
            result["shapiro_w"] = float(sw.statistic)
            result["shapiro_p"] = float(sw.pvalue)
            result["shapiro_n_tested"] = int(len(sample))
        except Exception:
            pass
    result["normality_note"] = (
        "Large samples can detect trivial departures from normality; inspect plots and scientific context."
        if n >= 200 else "Interpret tests alongside Q-Q plots; do not use a p-value alone to select a model."
    ) if n >= 3 else "At least three non-constant observations are required."
    return result


def grouped_distribution(df: pd.DataFrame, group: str, outcome: str) -> pd.DataFrame:
    d = df[[group, outcome]].copy()
    d[outcome] = pd.to_numeric(d[outcome], errors="coerce")
    d[outcome] = d[outcome].replace([np.inf, -np.inf], np.nan)
    d = d.dropna(subset=[group, outcome])
    if d.empty:
        return pd.DataFrame()
    rows = []
    for level, part in d.groupby(group, observed=True, dropna=False):
        x = part[outcome].astype(float)
        n = len(x); mean = float(x.mean()); sd = float(x.std(ddof=1)) if n > 1 else np.nan
        se = sd / np.sqrt(n) if n > 1 else np.nan
        crit = stats.t.ppf(.975, n - 1) if n > 1 else np.nan
        rows.append({group: level, "n_records": n, "mean": mean, "sd": sd,
                     "mean_ci_lower": mean - crit * se if n > 1 else np.nan,
                     "mean_ci_upper": mean + crit * se if n > 1 else np.nan,
                     "median": float(x.median()), "q1": float(x.quantile(.25)),
                     "q3": float(x.quantile(.75)), "minimum": float(x.min()),
                     "maximum": float(x.max())})
    return pd.DataFrame(rows)


def correlation_matrix(df: pd.DataFrame, columns: list[str], method: str = "spearman") -> tuple[pd.DataFrame, pd.DataFrame]:
    x = df[columns].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    corr = x.corr(method=method, min_periods=3)
    counts = pd.DataFrame(index=columns, columns=columns, dtype="int64")
    for a in columns:
        for b in columns:
            counts.loc[a, b] = int(x[[a, b]].dropna().shape[0])
    return corr, counts


def aggregate_to_animal(df: pd.DataFrame, animal_col: str, columns: list[str], method: str = "mean") -> pd.DataFrame:
    """Create one exploratory row per animal and retain stable categorical metadata."""
    if animal_col not in df:
        raise ValueError(f"Animal identifier '{animal_col}' is not present.")
    valid = [c for c in columns if c in df.columns]
    d = df[[animal_col] + valid].copy()
    for c in valid:
        d[c] = pd.to_numeric(d[c], errors="coerce").replace([np.inf, -np.inf], np.nan)
    d = d.dropna(subset=[animal_col])
    if method not in {"mean", "median"}:
        raise ValueError("Aggregation must be mean or median.")
    grouped = d.groupby(animal_col, observed=True)
    result = grouped[valid].agg(method).reset_index()
    # Preserve categorical descriptors for stratification. If an animal changes
    # category across records, expose that explicitly rather than choosing one.
    metadata = [c for c in df.columns if c != animal_col and c not in valid
                and (pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_categorical_dtype(df[c]) or pd.api.types.is_string_dtype(df[c]))]
    for col in metadata:
        def stable_value(values):
            observed = values.dropna().astype(str).unique()
            if len(observed) == 0:
                return pd.NA
            return observed[0] if len(observed) == 1 else "Multiple/varies"
        meta = df.dropna(subset=[animal_col]).groupby(animal_col, observed=True)[col].agg(stable_value)
        result[col] = result[animal_col].map(meta)
    return result


def categorical_frequency(df: pd.DataFrame, column: str) -> pd.DataFrame:
    s = df[column].astype("string").fillna("[Missing]")
    out = s.value_counts(dropna=False).rename_axis("category").reset_index(name="n")
    out["percent"] = out["n"] / max(len(s), 1) * 100
    return out
