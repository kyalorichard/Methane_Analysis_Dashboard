# Phase 17 Hotfix 1 — Phenotype Validation service bindings

## Issue
The Phenotype Validation page raised a `NameError` during Streamlit page execution. Its service-binding statement assigned a tuple containing unresolved names instead of resolving each callable through the service registry.

## Fix
The page now resolves each dependency independently:
- `phenotype_validation` → `distribution_diagnostics`
- `phenotype_group_profile` → `group_profile`
- `repeated_measure_diagnostics` → `repeated_measure_diagnostics`
- `phenotype_covariate_association` → `correlate_with_covariate`

## Regression protection
Added `tests/test_phenotype_validation_service_bindings.py` to assert that all four registry entries resolve to the expected callable.

## Validation
- Service-resolution smoke test: passed for all four callables.
- Python compilation: passed for the corrected page and registry.
- Full available test suite excluding `tests/test_dataset_formats.py`: 238 passed, 9 warnings.
- Streamlit browser/Cloud runtime was not available in this environment; live page rendering remains to be confirmed after deployment.
