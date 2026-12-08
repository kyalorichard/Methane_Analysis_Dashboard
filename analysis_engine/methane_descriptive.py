"""Methane-specific descriptive and protocol diagnostics.

These utilities are deliberately descriptive. They do not infer physical gas
flux from an AUC unless source units/calibration establish that interpretation.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats

PHENOTYPE_GROUPS = {
    "Methane concentration / signal": ["mean_methane", "max_methane", "methane_concentration", "methane_signal"],
    "Methane production / rate candidates": ["methane_rate_from_auc", "methane_rate", "production_rate", "auc_full_per_min", "AUC_per_sec", "AUC_peak_per_sec"],
    "Methane AUC / integrated signal": ["AUC_full", "AUC_3min", "AUC_peaks", "AUC_peaks_3min"],
    "Eructation frequency / rate": ["n_eruct", "mean_eruct", "max_eruct", "eruct_per_min", "eruct_rate_per_min_recalc"],
    "Respiration frequency / rate": ["n_resp", "mean_resp", "max_resp", "resp_rate_per_min"],
}


def phenotype_catalog(df: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    for group, candidates in PHENOTYPE_GROUPS.items():
        present=[c for c in candidates if c in df.columns]
        for c in present:
            rows.append({"phenotype_domain":group,"variable":c,"available":True,
                         "n_valid":int(pd.to_numeric(df[c],errors="coerce").replace([np.inf,-np.inf],np.nan).notna().sum())})
    return pd.DataFrame(rows, columns=["phenotype_domain","variable","available","n_valid"])


def duration_sensitivity_profile(df: pd.DataFrame, outcome: str, duration_col: str,
                                 animal_col: str | None = None, thresholds=None) -> tuple[pd.DataFrame, dict]:
    if outcome not in df or duration_col not in df:
        raise KeyError("Outcome and duration columns must exist.")
    d=df[[outcome,duration_col]+([animal_col] if animal_col and animal_col in df else [])].copy()
    d[outcome]=pd.to_numeric(d[outcome],errors="coerce")
    d[duration_col]=pd.to_numeric(d[duration_col],errors="coerce")
    d=d.replace([np.inf,-np.inf],np.nan).dropna(subset=[outcome,duration_col])
    d=d[d[duration_col]>0]
    if d.empty: raise ValueError("No records with positive duration and a valid outcome.")
    if thresholds is None:
        qs=d[duration_col].quantile([0,.25,.5,.75]).to_numpy()
        thresholds=sorted(set(float(max(0,x)) for x in qs))
    rows=[]
    for t in thresholds:
        x=d[d[duration_col]>=float(t)]
        y=x[outcome]
        rows.append({"minimum_duration_seconds":float(t),"n_records":int(len(x)),
                     "n_animals":int(x[animal_col].nunique()) if animal_col and animal_col in x else np.nan,
                     "mean":float(y.mean()) if len(y) else np.nan,"sd":float(y.std()) if len(y)>1 else np.nan,
                     "median":float(y.median()) if len(y) else np.nan,
                     "duration_median_seconds":float(x[duration_col].median()) if len(x) else np.nan})
    rho,p=stats.spearmanr(d[duration_col],d[outcome]) if len(d)>=3 and d[duration_col].nunique()>1 and d[outcome].nunique()>1 else (np.nan,np.nan)
    summary={"n_records":int(len(d)),"duration_min":float(d[duration_col].min()),"duration_median":float(d[duration_col].median()),
             "duration_max":float(d[duration_col].max()),"spearman_rho":float(rho),"spearman_p":float(p),
             "note":"Duration association is observational. Threshold analyses change the analysed sample and do not prove duration bias or justify a universal minimum."}
    return pd.DataFrame(rows),summary


def within_between_variability(df: pd.DataFrame, animal_col: str, outcome: str) -> tuple[pd.DataFrame, dict]:
    if animal_col not in df or outcome not in df: raise KeyError("Animal and outcome columns must exist.")
    d=df[[animal_col,outcome]].copy(); d[outcome]=pd.to_numeric(d[outcome],errors="coerce")
    d=d.replace([np.inf,-np.inf],np.nan).dropna()
    counts=d.groupby(animal_col)[outcome].size()
    means=d.groupby(animal_col)[outcome].mean()
    within=d.groupby(animal_col)[outcome].std(ddof=1)
    medians=d.groupby(animal_col)[outcome].median()
    table=pd.DataFrame({"animal":means.index.astype(str),"n_records":counts.values,"animal_mean":means.values,
                        "animal_median":medians.values,"within_animal_sd":within.reindex(means.index).values})
    grand=float(d[outcome].mean()) if len(d) else np.nan
    between=float(means.std(ddof=1)) if len(means)>1 else np.nan
    within_pooled=float(np.sqrt(np.nanmean(np.square(within.to_numpy())))) if within.notna().any() else np.nan
    result={"n_animals":int(len(means)),"n_records":int(len(d)),"animals_with_repeats":int((counts>=2).sum()),
            "grand_mean":grand,"sd_of_animal_means_between_animal":between,
            "rms_within_animal_sd":within_pooled,
            "within_to_between_sd_ratio":float(within_pooled/between) if np.isfinite(within_pooled) and np.isfinite(between) and between>0 else np.nan,
            "note":"Descriptive decomposition of animal means and within-animal SDs; unequal repeat counts and time trends can affect these summaries. This is not a substitute for a fitted variance-components model."}
    return table,result


def protocol_strata(df: pd.DataFrame, outcome: str, protocol_col: str, animal_col: str | None=None) -> pd.DataFrame:
    if outcome not in df or protocol_col not in df: raise KeyError("Outcome and protocol columns must exist.")
    d=df[[outcome,protocol_col]+([animal_col] if animal_col and animal_col in df else [])].copy()
    d[outcome]=pd.to_numeric(d[outcome],errors="coerce")
    d=d.replace([np.inf,-np.inf],np.nan).dropna(subset=[outcome,protocol_col])
    out=d.groupby(protocol_col,dropna=False).agg(n_records=(outcome,"size"),mean=(outcome,"mean"),sd=(outcome,"std"),
        median=(outcome,"median"),q1=(outcome,lambda x:x.quantile(.25)),q3=(outcome,lambda x:x.quantile(.75))).reset_index()
    if animal_col and animal_col in d:
        n=d.groupby(protocol_col)[animal_col].nunique().rename("n_animals").reset_index()
        out=out.merge(n,on=protocol_col,how="left")
    return out.sort_values("n_records",ascending=False)


def scientific_interpretation(outcome: str, duration_summary: dict | None=None,
                              variability_summary: dict | None=None,
                              protocol_table: pd.DataFrame | None=None) -> list[str]:
    """Rule-based, auditable narrative; no causal claims or fabricated p-values."""
    notes=[f"The selected outcome was {outcome}. Interpret its biological meaning using the source variable definition, measurement units and instrument calibration."]
    if duration_summary:
        rho=duration_summary.get("spearman_rho",np.nan); p=duration_summary.get("spearman_p",np.nan)
        if np.isfinite(rho):
            strength="positive" if rho>0 else "negative" if rho<0 else "negligible"
            notes.append(f"Recording duration showed a {strength} rank association with the outcome (Spearman rho={rho:.2f}, p={p:.3g}). This is an observational association and may reflect protocol or biological differences.")
        notes.append("Compare duration-threshold results alongside retained record and animal counts; do not select a threshold solely to improve the observed outcome.")
    if variability_summary:
        v=variability_summary
        notes.append(f"The dataset contains {v.get('n_animals',0):,} animals, of which {v.get('animals_with_repeats',0):,} have at least two valid records. The SD of animal means is {v.get('sd_of_animal_means_between_animal',np.nan):.3g}; the root-mean-square within-animal SD is {v.get('rms_within_animal_sd',np.nan):.3g}.")
        notes.append("These are descriptive variability summaries. For inference, model animal-level clustering and, where relevant, occasion, time, diet, site and other design factors.")
    if protocol_table is not None and not protocol_table.empty:
        notes.append(f"The selected protocol factor has {len(protocol_table)} observed levels. Inspect group sizes and animal representation before interpreting differences; sparse or confounded levels should not be treated as independent causal effects.")
    notes.append("AUC-derived values are retained as signal summaries unless the measurement units, calibration and integration procedure establish a physical emission quantity. Do not label AUC divided by duration as an emission rate without that validation.")
    return notes
