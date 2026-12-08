"""Shared validation wrappers and result summaries for regression/classification."""
from __future__ import annotations
import pandas as pd
from analysis_engine.result_contracts import build_analysis_result
from analysis_engine.data_provenance import dataframe_fingerprint


def regression_metrics_result(df, outcome, features, animal_id, metrics, n_splits=5):
    errors = metrics.get("error", pd.Series(dtype=object)).dropna().astype(str).tolist() if "error" in metrics else []
    successful = metrics.dropna(subset=["rmse_mean"]) if "rmse_mean" in metrics else metrics.iloc[0:0]
    return build_analysis_result(
        analysis_type="grouped_regression_benchmark", method="GroupKFold with animal-disjoint folds",
        estimand="Out-of-fold predictive performance for animals not represented in the corresponding training fold",
        status="completed" if len(successful) else "warning",
        dataset_fingerprint=dataframe_fingerprint(df), n_records=len(df),
        n_animals=int(df[animal_id].nunique()) if animal_id in df else None,
        validation={"strategy": "GroupKFold", "group_column": animal_id,
                    "n_splits": int(min(n_splits, df[animal_id].nunique())) if animal_id in df else None,
                    "preprocessing_inside_fold": True},
        diagnostics={"n_successful_models": int(len(successful)), "n_failed_models": int(len(errors))},
        tables={"model_metrics": metrics}, warnings=errors,
        caveats=["Repeated records from one animal are kept in the same validation fold.",
                 "Validation estimates performance for animals drawn from a comparable population; external herd/site validation may still be required.",
                 "Predictors must be available at the intended prediction time and must not be derived from the target."],
        parameters={"outcome": outcome, "features": list(features)})


def classification_metrics_result(df, outcome, features, animal_id, metrics, matrices, labels, n_splits=5):
    errors = metrics.get("error", pd.Series(dtype=object)).dropna().astype(str).tolist() if "error" in metrics else []
    successful = metrics.dropna(subset=["macro_f1"]) if "macro_f1" in metrics else metrics.iloc[0:0]
    return build_analysis_result(
        analysis_type="grouped_classification_benchmark", method="StratifiedGroupKFold by animal",
        estimand="Out-of-fold classification performance for animals not represented in the corresponding training fold",
        status="completed" if len(successful) else "warning",
        dataset_fingerprint=dataframe_fingerprint(df), n_records=len(df),
        n_animals=int(df[animal_id].nunique()) if animal_id in df else None,
        validation={"strategy": "StratifiedGroupKFold", "group_column": animal_id,
                    "n_splits": int(min(n_splits, df[animal_id].nunique())) if animal_id in df else None,
                    "preprocessing_inside_fold": True},
        diagnostics={"class_labels": labels, "confusion_matrices": matrices},
        tables={"model_metrics": metrics}, warnings=errors,
        caveats=["Repeated records from one animal are kept in the same validation fold.",
                 "Class imbalance should be assessed using balanced accuracy and macro-F1, not accuracy alone.",
                 "External validation is recommended before deployment."],
        parameters={"outcome": outcome, "features": list(features)})


def grouped_regression_result(df, outcome, features, animal_id, n_splits=5,
                              selected_models=None, settings=None) -> dict:
    from analysis_engine.ml import grouped_regression_benchmark
    metrics = grouped_regression_benchmark(df, outcome, features, animal_id,
        n_splits=n_splits, selected_models=selected_models, settings=settings)
    result = regression_metrics_result(df, outcome, features, animal_id, metrics, n_splits)
    result["parameters"]["selected_models"] = selected_models or []
    return result


def grouped_classification_result(df, outcome, features, animal_id, n_splits=5,
                                  selected_models=None, seed=42) -> dict:
    from analysis_engine.research_hardening import grouped_classification_benchmark
    metrics, matrices, labels = grouped_classification_benchmark(
        df, outcome, features, animal_id, selected_models=selected_models,
        n_splits=n_splits, seed=seed)
    result = classification_metrics_result(df, outcome, features, animal_id,
                                           metrics, matrices, labels, n_splits)
    result["parameters"]["selected_models"] = selected_models or []
    result["parameters"]["random_seed"] = seed
    return result
