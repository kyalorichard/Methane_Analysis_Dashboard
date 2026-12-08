"""Regression tests for the phenotype validation page service bindings."""
from analysis_engine.service_registry import get_service


def test_phenotype_validation_page_services_resolve_to_callables():
    expected = {
        "phenotype_validation": "distribution_diagnostics",
        "phenotype_group_profile": "group_profile",
        "repeated_measure_diagnostics": "repeated_measure_diagnostics",
        "phenotype_covariate_association": "correlate_with_covariate",
    }
    for service_name, function_name in expected.items():
        service = get_service(service_name)
        assert callable(service)
        assert service.__name__ == function_name
