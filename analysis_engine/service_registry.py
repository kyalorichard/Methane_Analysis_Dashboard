"""Canonical dispatch registry for shared scientific computations.

UI pages own interaction and visualisation; computations belong in these services.
Methods with different estimands (e.g. balanced-panel versus long-format ICC)
remain distinct and are named explicitly to prevent accidental substitution.
"""
from __future__ import annotations

SERVICE_MAP = {
    # Data quality and provenance
    "dataframe_fingerprint": ("analysis_engine.data_provenance", "dataframe_fingerprint"),
    "run_quality_control": ("analysis_engine.quality_control", "run_quality_control"),
    "findings_frame": ("analysis_engine.quality_control", "findings_frame"),
    "configured_range_mask": ("analysis_engine.quality_control", "configured_range_mask"),
    "row_level_qc": ("analysis_engine.quality_control", "flag_data_quality_rows"),
    "configured_range_summary": ("analysis_engine.quality_control", "configured_range_summary"),
    "apply_qc_disposition": ("analysis_engine.quality_control", "apply_range_disposition"),
    # Canonical mixed-effects and shared model workflows
    "animal_random_intercept": ("analysis_engine.mixed_models", "fit_animal_random_intercept"),
    "animal_blups": ("analysis_engine.blup", "fit_animal_blups"),
    "blup_ml_frame": ("analysis_engine.blup", "make_blup_ml_frame"),
    "grouped_regression_result": ("analysis_engine.validation", "grouped_regression_result"),
    "grouped_classification_result": ("analysis_engine.validation", "grouped_classification_result"),
    "coefficient_table": ("analysis_engine.result_contracts", "coefficient_table"),
    "mixed_effects_summary": ("analysis_engine.research_hardening", "fit_mixed_effects"),
    "grouped_classification": ("analysis_engine.research_hardening", "grouped_classification_benchmark"),
    "assign_emitter_tails": ("analysis_engine.emitter_thresholds", "assign_emitter_tails"),
    "build_emitter_cohorts": ("analysis_engine.emitters", "build_emitter_cohorts"),
    "classify_emitters_by_round": ("analysis_engine.emitter_tracking", "classify_emitters_by_round"),
    "emitter_group_summary": ("analysis_engine.emitters", "emitter_group_summary"),
    "emitter_profile": ("analysis_engine.emitters", "emitter_profile"),
    "emitter_persistence_summary": ("analysis_engine.emitter_tracking", "emitter_persistence_summary"),
    "preprocess_frame": ("analysis_engine.settings_runtime", "preprocess_frame"),
    "settings_consumption_report": ("analysis_engine.settings_runtime", "settings_consumption_report"),
    "fit_ols": ("analysis_engine.statistics", "fit_ols"),
    "fit_gee": ("analysis_engine.statistics", "fit_gee"),
    "fit_mixedlm": ("analysis_engine.statistics", "fit_mixedlm"),
    "fit_allometric_scaling": ("analysis_engine.advanced_research", "fit_allometric_scaling"),
    "grouped_regression": ("analysis_engine.ml", "grouped_regression_benchmark"),
    "nested_grouped_regression": ("analysis_engine.ml", "nested_grouped_regression_benchmark"),
    "configured_estimator": ("analysis_engine.ml", "configured_estimator"),
    "grouped_model_comparison": ("analysis_engine.model_comparison", "compare_grouped_models"),
    "pca_scores": ("analysis_engine.unsupervised", "pca_scores"),
    "animal_profiles": ("analysis_engine.unsupervised", "animal_profiles"),
    "cluster_diagnostics": ("analysis_engine.unsupervised", "cluster_diagnostics"),
    "compare_clusterers": ("analysis_engine.unsupervised", "compare_clusterers"),
    "group_comparison": ("analysis_engine.advanced", "group_comparison"),
    "bootstrap_icc": ("analysis_engine.reliability", "bootstrap_long_format_icc1"),
    "bland_altman": ("analysis_engine.advanced", "bland_altman"),
    "fit_allometry": ("analysis_engine.advanced", "fit_allometry"),
    "fit_quantile_regression": ("analysis_engine.advanced", "fit_quantile_regression"),
    "duration_sensitivity": ("analysis_engine.advanced", "duration_sensitivity"),
    "tost_independent": ("analysis_engine.advanced", "tost_independent"),
    "cluster_stability": ("analysis_engine.advanced", "cluster_stability"),
    "repeatability_long_format": ("analysis_engine.reliability", "estimate_long_format_icc1"),
    "repeatability_balanced_panel": ("analysis_engine.reliability", "estimate_balanced_panel_icc"),
    "repeatability_mixed_model": ("analysis_engine.reliability", "estimate_mixed_model_icc"),
    "build_reliability_panel": ("analysis_engine.reliability", "build_subject_occasion_panel"),
    "fit_longitudinal_mixed_model": ("analysis_engine.longitudinal", "fit_longitudinal_mixed_model"),
    "longitudinal_predictions": ("analysis_engine.longitudinal", "longitudinal_prediction_frame"),
    "longitudinal_diagnostics": ("analysis_engine.longitudinal", "longitudinal_residual_diagnostics"),
    "compare_longitudinal_models": ("analysis_engine.longitudinal", "compare_longitudinal_models"),
    "population_average_gee": ("analysis_engine.advanced_inference", "fit_population_average_gee"),
    "cluster_robust_ols": ("analysis_engine.advanced_inference", "fit_cluster_robust_ols"),
    "missingness_audit": ("analysis_engine.advanced_inference", "missingness_audit"),
    "delta_missing_outcome_sensitivity": ("analysis_engine.advanced_inference", "delta_adjusted_group_sensitivity"),
    "multiple_testing_adjustment": ("analysis_engine.advanced_inference", "adjust_multiple_comparisons"),
    "within_between_variability": ("analysis_engine.reliability", "within_between_variability"),
    "bland_altman_paired": ("analysis_engine.reliability", "bland_altman_paired"),
    "phenotype_validation": ("analysis_engine.phenotype_validation", "distribution_diagnostics"),
    "phenotype_group_profile": ("analysis_engine.phenotype_validation", "group_profile"),
    "repeated_measure_diagnostics": ("analysis_engine.phenotype_validation", "repeated_measure_diagnostics"),
    "phenotype_covariate_association": ("analysis_engine.phenotype_validation", "correlate_with_covariate"),
    "descriptive_statistics": ("analysis_engine.advanced_descriptive", "descriptive_statistics"),
    "distribution_tests": ("analysis_engine.advanced_descriptive", "distribution_tests"),
    "grouped_distribution": ("analysis_engine.advanced_descriptive", "grouped_distribution"),
    "correlation_matrix": ("analysis_engine.advanced_descriptive", "correlation_matrix"),
    "animal_level_aggregation": ("analysis_engine.advanced_descriptive", "aggregate_to_animal"),
    "categorical_frequency": ("analysis_engine.advanced_descriptive", "categorical_frequency"),
    "phenotype_evidence": ("analysis_engine.research_intelligence", "phenotype_evidence_matrix"),
    "prepare_forecast_series": ("analysis_engine.time_series_forecasting", "prepare_series"),
    "compare_forecasters": ("analysis_engine.time_series_forecasting", "compare_forecasters"),
    "report_bundle": ("analysis_engine.standalone_pipeline", "build_analysis_bundle"),
    "publication_bundle": ("analysis_engine.publication", "build_publication_bundle"),
    "publication_tables": ("analysis_engine.publication", "publication_tables"),
    "scientific_report": ("analysis_engine.scientific_reports", "build_scientific_report"),
}

def get_service(name: str):
    import importlib
    if name not in SERVICE_MAP:
        raise KeyError(f"Unknown analysis service: {name}")
    module_name, attr = SERVICE_MAP[name]
    return getattr(importlib.import_module(module_name), attr)

def service_names():
    return tuple(sorted(SERVICE_MAP))
