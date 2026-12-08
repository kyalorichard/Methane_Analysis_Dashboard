"""Restore the active project and saved dataset after a Streamlit browser refresh.

The URL carries opaque project/dataset identifiers, not dataset contents. Every
restore is re-authorized by the selected storage backend before bytes are loaded.
"""
from __future__ import annotations

from typing import Any

_DATASET_STATE_KEYS = (
    "data", "raw_data_snapshot", "data_name", "active_dataset_name",
    "active_dataset_id", "active_dataset_key", "roles", "dataset_profile",
    "cleaning_log", "measurement_protocol", "protocol_instrument",
    "protocol_method", "protocol_units", "protocol_calibration",
    "protocol_ref", "protocol_min_duration",
)


_DATASET_RESULT_STATE_KEYS = {
    "central_qc_report", "central_qc_report_fingerprint", "central_qc_history",
    "central_qc_rules", "central_qc_working_data", "central_qc_working_actions",
    "central_qc_working_source_fingerprint", "central_qc_activated_data",
    "central_qc_activated_source_fingerprint", "central_qc_disposition_rows",
    "central_qc_registry_status", "forecast_series", "forecast_results",
    "forecast_meta", "ml_benchmark_results", "ml_benchmark_selection",
    "nested_ml_results", "cluster_metrics", "cluster_labels",
    "conventional_ml_comparison_result", "conventional_ml_comparison_config",
    "phenotype_validation_association", "phenotype_validation_association_signature",
    "phenotype_validation_paired", "phenotype_validation_points",
    "phenotype_validation_repeatability", "phenotype_validation_session_summary",
    "r61_ba_result", "r61_icc_result", "r61_mixed_icc_result",
    "r61_variance_result", "r62_external_result", "r63_external_class_result",
    "r65_registry_predictions", "scientific_report_documents",
    "animal_blup_result", "blup_ml_result", "ml_benchmark_result_contract",
    "r62_classification_contract", "canonical_statistical_model_summary",
    "canonical_statistical_effects", "canonical_statistical_result_contract",
    "blup_ml_predictors", "blup_ml_models", "descriptive_analysis_completed",
    "longitudinal_emitter_analysis_completed",
    "importance_metrics", "importance_results", "allo_result", "ar_mixed_result",
    "ar_prediction_diagnostics", "ar_spline_result", "ar_trait_result",
    "ar_trajectory_result", "boot_result", "calibration_result",
    "canonical_group_comparison", "comparison_artifacts",
    "integrated_analysis_restore_config", "longitudinal_model_comparison",
    "phase5_cluster_ols_result", "phase5_delta_result", "phase5_gee_result",
    "phase5_missing_result", "qreg_result",
}

def clear_dataset_analysis_state(state: Any) -> None:
    """Remove cached results whose validity depends on the active dataset."""
    for key in _DATASET_RESULT_STATE_KEYS:
        state.pop(key, None)
    for key in list(state.keys()):
        if key.startswith(("ar_", "phase5_", "r61_", "r62_", "r63_", "r65_")):
            state.pop(key, None)


def _param(params: Any, key: str) -> str:
    value = params.get(key, "")
    if isinstance(value, (list, tuple)):
        value = value[0] if value else ""
    return str(value or "").strip()


def set_workspace_query_params(params: Any, project_id: str | None, dataset_id: str | None = None) -> None:
    """Persist active selection in the browser URL so refresh/page changes can restore it."""
    if project_id:
        params["project_id"] = str(project_id)
    elif "project_id" in params:
        del params["project_id"]
    if dataset_id:
        params["dataset_id"] = str(dataset_id)
    elif "dataset_id" in params:
        del params["dataset_id"]


def _clear_dataset_state(state: Any) -> None:
    for key in _DATASET_STATE_KEYS:
        state.pop(key, None)


def restore_workspace_selection(principal: Any, params: Any, state: Any, store: Any) -> bool:
    """Restore an authorized project/dataset from URL selection; return True if changed.

    Dataset bytes are always loaded from persistent project storage. No uploaded file
    or DataFrame is serialized into the URL or browser query string.
    """
    project_id = _param(params, "project_id")
    dataset_id = _param(params, "dataset_id")
    if not project_id:
        return False

    if (state.get("active_project_id") == project_id
            and ((dataset_id and state.get("active_dataset_id") == dataset_id and "data" in state)
                 or (not dataset_id and not state.get("active_dataset_id")))):
        return False

    # get_project and load_dataset enforce tenant and project membership on both backends.
    project = store.get_project(principal.tenant_id, project_id, principal.subject)
    previous_project = state.get("active_project_id")
    previous_dataset = state.get("active_dataset_id")
    if previous_project != project_id:
        _clear_dataset_state(state)
        clear_dataset_analysis_state(state)
        state.pop("analysis_settings_scope_key", None)
        state.pop("analysis_species_scope", None)

    state["active_project_id"] = project_id
    state["active_project_name"] = project["name"]
    state["active_project_species"] = project["species"]
    state["analysis_project_scope"] = project_id
    state["analysis_project_legacy_scope"] = project["name"]
    state["analysis_species_scope"] = str(project["species"]).lower()
    state["species"] = project["species"]

    if not dataset_id:
        if state.get("active_dataset_id"):
            clear_dataset_analysis_state(state)
            _clear_dataset_state(state)
        return previous_project != project_id

    if state.get("active_dataset_id") == dataset_id and "data" in state:
        return False
    if previous_dataset != dataset_id and (previous_dataset or "data" in state):
        clear_dataset_analysis_state(state)

    df, name, species = store.load_dataset(
        principal.tenant_id, project_id, dataset_id, principal.subject
    )
    config = store.get_dataset_configuration(
        principal.tenant_id, principal.subject, project_id, dataset_id
    )
    from platform_core.species import infer_species_roles
    from platform_core.data_governance import inspect_dataset

    restored_species = config.get("species") or species or project["species"]
    inferred_roles = infer_species_roles(df.columns, restored_species)
    saved_roles = config.get("variable_mapping") or {}
    # Discard stale mappings whose source columns no longer exist, while preserving
    # valid user-selected roles and filling unmapped roles from the species adapter.
    roles = dict(inferred_roles)
    roles.update({k: v for k, v in saved_roles.items() if isinstance(v, str) and v in df.columns})
    protocol = config.get("measurement_protocol") or {}

    state["data"] = df
    state["raw_data_snapshot"] = df.copy(deep=True)
    state["cleaning_log"] = []
    state["data_name"] = name
    state["active_dataset_name"] = name
    state["active_dataset_id"] = dataset_id
    state["species"] = restored_species
    state["roles"] = roles
    state["measurement_protocol"] = protocol
    state["protocol_instrument"] = protocol.get("instrument", "")
    state["protocol_method"] = protocol.get("method", "Not specified")
    state["protocol_units"] = protocol.get("units", "")
    state["protocol_calibration"] = protocol.get("calibration_status", "Not documented")
    state["protocol_ref"] = protocol.get("protocol_reference", "")
    state["protocol_min_duration"] = protocol.get("minimum_recording_duration_seconds", 0.0)
    state["dataset_profile"] = inspect_dataset(df, restored_species)
    try:
        from analysis_engine.research_intelligence import dataframe_fingerprint
        state["active_dataset_key"] = dataframe_fingerprint(df)[:16]
    except Exception:
        state["active_dataset_key"] = str(dataset_id)
    state["last_opened_project_id"] = project_id
    return True
