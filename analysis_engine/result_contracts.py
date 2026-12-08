"""Shared, serialisable result contracts for scientific analyses.

The contract standardises metadata and interpretation safeguards without forcing
all legacy estimators to change their statistical return type.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import numpy as np
import pandas as pd

RESULT_SCHEMA_VERSION = "1.0"


def _safe(value: Any):
    if isinstance(value, dict): return {str(k): _safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)): return [_safe(v) for v in value]
    if isinstance(value, pd.DataFrame): return {"rows": int(len(value)), "columns": [str(c) for c in value.columns]}
    if isinstance(value, (np.integer,)): return int(value)
    if isinstance(value, (np.floating,)): return float(value) if np.isfinite(value) else None
    if isinstance(value, (np.bool_,)): return bool(value)
    if isinstance(value, (datetime,)): return value.isoformat()
    if value is pd.NA: return None
    if isinstance(value, float) and not np.isfinite(value): return None
    if isinstance(value, (str, int, float, bool)) or value is None: return value
    return str(value)


def build_analysis_result(*, analysis_type: str, method: str, estimand: str,
                          status: str = "completed", dataset_fingerprint: str | None = None,
                          n_records: int | None = None, n_animals: int | None = None,
                          validation: dict | None = None, diagnostics: dict | None = None,
                          tables: dict | None = None, warnings: list[str] | None = None,
                          caveats: list[str] | None = None, parameters: dict | None = None) -> dict:
    """Create the common result envelope used by statistical and ML services."""
    if status not in {"completed", "warning", "failed", "not_run"}:
        raise ValueError("status must be completed, warning, failed or not_run")
    return {
        "schema_version": RESULT_SCHEMA_VERSION,
        "analysis_type": str(analysis_type), "method": str(method),
        "estimand": str(estimand), "status": status,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "provenance": {"dataset_fingerprint_sha256": dataset_fingerprint,
                       "n_records": n_records, "n_animals": n_animals},
        "validation": _safe(validation or {}),
        "diagnostics": _safe(diagnostics or {}),
        "tables": tables or {}, "warnings": list(warnings or []),
        "scientific_caveats": list(caveats or []),
        "parameters": _safe(parameters or {}),
    }


def validate_result_contract(result: dict) -> list[str]:
    """Return contract violations; empty list means structurally valid."""
    required = {"schema_version", "analysis_type", "method", "estimand", "status",
                "created_utc", "provenance", "validation", "diagnostics", "tables",
                "warnings", "scientific_caveats", "parameters"}
    issues = [f"Missing result field: {key}" for key in sorted(required - set(result or {}))]
    if result and result.get("status") not in {"completed", "warning", "failed", "not_run"}:
        issues.append("Invalid result status")
    if result and not isinstance(result.get("tables", {}), dict): issues.append("tables must be a dictionary")
    if result and not isinstance(result.get("warnings", []), list): issues.append("warnings must be a list")
    return issues


def coefficient_table(fitted_model, alpha: float = .05) -> pd.DataFrame:
    """Return a consistent fixed-effect coefficient table for OLS, GEE or MixedLM."""
    if not 0 < float(alpha) < 1:
        raise ValueError("alpha must be between 0 and 1")
    if hasattr(fitted_model, "fe_params"):
        estimates = pd.Series(fitted_model.fe_params, dtype=float)
        names = list(estimates.index)
        standard_errors = pd.Series(fitted_model.bse_fe, index=names, dtype=float)
        p_values = pd.Series(fitted_model.pvalues).reindex(names).astype(float)
        ci_frame = fitted_model.conf_int()
        ci = ci_frame.loc[names].to_numpy(dtype=float) if isinstance(ci_frame, pd.DataFrame) else np.asarray(ci_frame, dtype=float)[:len(names), :]
    else:
        names = list(getattr(fitted_model.model, "exog_names", []))
        params = np.asarray(fitted_model.params, dtype=float)
        if not names or len(names) != len(params):
            names = [f"term_{i+1}" for i in range(len(params))]
        estimates = pd.Series(params, index=names)
        standard_errors = pd.Series(np.asarray(fitted_model.bse, dtype=float), index=names)
        p_values = pd.Series(np.asarray(fitted_model.pvalues, dtype=float), index=names)
        ci = np.asarray(fitted_model.conf_int(), dtype=float)
    if ci.shape[0] != len(names):
        raise ValueError("Confidence intervals do not align with the fixed-effect estimates.")
    out = pd.DataFrame({"term": names, "estimate": estimates.values,
        "std_error": standard_errors.values, "p_value": p_values.values,
        "ci_lower": ci[:, 0], "ci_upper": ci[:, 1]})
    out["significant_at_alpha"] = out["p_value"] < float(alpha)
    return out
