"""Animal-level phenotypic BLUP extraction from a Gaussian random-intercept model.

These are conditional random-effect predictions for the observed phenotype model,
not genetic breeding values. Genetic evaluation requires pedigree/genomic
relationship matrices and a suitable animal model.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from analysis_engine.mixed_models import fit_animal_random_intercept
from analysis_engine.data_provenance import dataframe_fingerprint
from analysis_engine.result_contracts import build_analysis_result, coefficient_table

BLUP_CAVEATS = [
    "Animal random effects are phenotypic conditional predictions (BLUPs), not genetic estimated breeding values.",
    "No pedigree or genomic relationship matrix is used; these estimates must not be used as genetic merit or selection values.",
    "BLUP shrinkage depends on the fitted variance components and the number and precision of records per animal.",
    "Estimates are conditional on the selected fixed effects, outcome definition, protocol and observed dataset.",
]


def fit_animal_blups(df: pd.DataFrame, outcome: str, animal_id: str,
                     fixed_effects: list[str] | None = None, session_col: str | None = None,
                     reml: bool = True) -> dict:
    """Fit canonical random-intercept model and return standardised animal BLUPs."""
    fixed_effects = list(fixed_effects or [])
    fit, used, diagnostics = fit_animal_random_intercept(
        df, outcome, animal_id, fixed_effects=fixed_effects,
        session_col=session_col, reml=reml, min_records=3,
    )
    random = fit.random_effects
    rows = []
    for animal, values in random.items():
        effect = float(np.asarray(values).reshape(-1)[0])
        try:
            conditional_var = float(np.asarray(fit.random_effects_cov[animal]).reshape(-1)[0])
        except Exception:
            conditional_var = np.nan
        rows.append({animal_id: animal, "animal_random_effect_blup": effect,
                     "conditional_variance": conditional_var,
                     "conditional_se": float(np.sqrt(max(conditional_var, 0))) if np.isfinite(conditional_var) else np.nan,
                     "n_records": int((used[animal_id] == animal).sum())})
    blups = pd.DataFrame(rows).sort_values("animal_random_effect_blup", ascending=False).reset_index(drop=True)
    var_animal = float(diagnostics["random_intercept_variance"])
    if var_animal > 0:
        blups["conditional_reliability"] = 1 - blups["conditional_variance"] / var_animal
        blups["conditional_reliability"] = blups["conditional_reliability"].clip(0, 1)
    else:
        blups["conditional_reliability"] = np.nan
    result = build_analysis_result(
        analysis_type="animal_phenotypic_blup", method="Gaussian linear mixed-effects random intercept",
        estimand="Animal-specific conditional random-intercept deviation from the fixed-effect population mean",
        status="completed" if diagnostics["converged"] else "warning",
        dataset_fingerprint=dataframe_fingerprint(df), n_records=len(used),
        n_animals=int(used[animal_id].nunique()),
        validation={"converged": diagnostics["converged"], "optimizer": diagnostics["optimizer"],
                    "reml": bool(reml), "independent_group": animal_id},
        diagnostics=diagnostics, tables={"animal_blups": blups, "fixed_effects": coefficient_table(fit)},
        warnings=list(diagnostics.get("warnings", [])), caveats=BLUP_CAVEATS,
        parameters={"outcome": outcome, "animal_id": animal_id,
                    "fixed_effects": fixed_effects, "session_col": session_col},
    )
    return result


def make_blup_ml_frame(df: pd.DataFrame, blup_result: dict, animal_id: str,
                       features: list[str]) -> pd.DataFrame:
    """Build one-row-per-animal ML frame to predict a phenotypic BLUP proxy.

    Predictors used as fixed effects in the BLUP model are rejected to reduce
    circular target reconstruction. This remains exploratory proxy prediction,
    not genetic prediction or independent validation of breeding merit.
    """
    if "animal_blups" not in blup_result.get("tables", {}):
        raise ValueError("A completed BLUP result is required before ML integration.")
    blup = blup_result["tables"]["animal_blups"]
    if animal_id not in blup or animal_id not in df:
        raise ValueError("Animal ID must be present in both the source data and BLUP table.")
    features = list(dict.fromkeys(features))
    if not features: raise ValueError("Select at least one animal-level predictor.")
    forbidden = {animal_id, "animal_random_effect_blup", "conditional_variance", "conditional_se", "conditional_reliability"}
    forbidden.update(blup_result.get("parameters", {}).get("fixed_effects", []))
    forbidden.update([blup_result.get("parameters", {}).get("outcome"),
                      blup_result.get("parameters", {}).get("session_col")])
    forbidden.discard(None)
    invalid = sorted(set(features) & forbidden)
    if invalid: raise ValueError(f"Remove animal ID, BLUP outputs and BLUP-model fixed effects from predictors: {invalid}")
    missing = [c for c in features if c not in df]
    if missing: raise ValueError(f"Predictor columns are missing: {missing}")
    agg = {c: ("median" if pd.api.types.is_numeric_dtype(df[c]) else "first") for c in features}
    animal_features = df.groupby(animal_id, dropna=True).agg(agg).reset_index()
    out = blup[[animal_id, "animal_random_effect_blup", "n_records", "conditional_reliability"]].merge(
        animal_features, on=animal_id, how="inner", validate="one_to_one")
    out = out.dropna(subset=["animal_random_effect_blup", animal_id])
    if out[animal_id].nunique() < 5:
        raise ValueError("At least five animals with BLUPs and predictors are required for grouped ML.")
    out.attrs["scientific_note"] = (
        "Grouped ML predicts estimated phenotypic random-effect BLUPs. Scores describe agreement with these estimated targets, "
        "not genetic merit, heritability or prediction of true breeding values."
    )
    return out
