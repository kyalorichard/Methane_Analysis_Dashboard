import numpy as np
import pandas as pd
import pytest

from analysis_engine.blup import fit_animal_blups, make_blup_ml_frame
from analysis_engine.navigation import PRIMARY_NAVIGATION_GROUPS, navigation_targets
from analysis_engine.result_contracts import validate_result_contract
from analysis_engine.service_registry import get_service
from analysis_engine.validation import grouped_regression_result


def synthetic_repeated_data(n_animals=30, seed=19):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_animals):
        animal_effect = rng.normal(0, 1)
        for round_no in range(3):
            rows.append({
                "animal_id": f"A{i:03d}",
                "methane_signal": 12 + animal_effect + 0.25 * round_no + rng.normal(0, 0.5),
                "weight": 35 + i * 0.2 + rng.normal(0, 1),
                "feed_intake": 1.5 + 0.08 * i + rng.normal(0, 0.1),
                "round": f"R{round_no + 1}",
            })
    return pd.DataFrame(rows)


def test_result_contract_has_standard_fields_and_validation():
    df = synthetic_repeated_data()
    result = get_service("animal_blups")(df, "methane_signal", "animal_id", ["weight"], "round")
    assert validate_result_contract(result) == []
    assert result["schema_version"] == "1.0"
    assert result["analysis_type"] == "animal_phenotypic_blup"


def test_blup_extraction_returns_one_animal_row_and_not_genetic_claim():
    df = synthetic_repeated_data()
    result = fit_animal_blups(df, "methane_signal", "animal_id", ["weight"], "round")
    table = result["tables"]["animal_blups"]
    assert len(table) == df.animal_id.nunique()
    assert table.animal_id.is_unique
    assert {"animal_random_effect_blup", "conditional_se", "conditional_reliability", "n_records"}.issubset(table)
    assert any("not genetic" in note.lower() for note in result["scientific_caveats"])
    assert "fixed_effects" in result["tables"]


def test_blup_ml_frame_is_one_row_per_animal_and_rejects_fixed_effects():
    df = synthetic_repeated_data()
    result = fit_animal_blups(df, "methane_signal", "animal_id", ["weight"], "round")
    with pytest.raises(ValueError, match="fixed effects"):
        make_blup_ml_frame(df, result, "animal_id", ["weight"])
    with pytest.raises(ValueError, match="fixed effects"):
        make_blup_ml_frame(df, result, "animal_id", ["methane_signal"])
    frame = make_blup_ml_frame(df, result, "animal_id", ["feed_intake"])
    assert len(frame) == df.animal_id.nunique()
    assert frame.animal_id.is_unique
    assert "animal_random_effect_blup" in frame


def test_grouped_regression_result_uses_standard_validation_contract():
    df = synthetic_repeated_data()
    result = fit_animal_blups(df, "methane_signal", "animal_id", ["weight"], "round")
    frame = make_blup_ml_frame(df, result, "animal_id", ["feed_intake"])
    ml_result = grouped_regression_result(frame, "animal_random_effect_blup", ["feed_intake"],
                                          "animal_id", n_splits=5, selected_models=["Ridge"])
    assert validate_result_contract(ml_result) == []
    assert ml_result["validation"]["strategy"] == "GroupKFold"
    assert ml_result["validation"]["group_column"] == "animal_id"
    assert "model_metrics" in ml_result["tables"]


def test_navigation_targets_are_unique_and_primary_route_is_compact():
    targets = navigation_targets()
    assert len(targets) == len(set(targets))
    assert len(PRIMARY_NAVIGATION_GROUPS) == 8
    assert len(navigation_targets()) == sum(len(links) for _, links in PRIMARY_NAVIGATION_GROUPS)
    assert len(navigation_targets()) == len(set(navigation_targets()))


def test_dataset_switch_clears_blup_and_standardised_model_results():
    from platform_core.workspace_session import clear_dataset_analysis_state
    state = {
        "animal_blup_result": {"old": True},
        "blup_ml_result": {"old": True},
        "ml_benchmark_result_contract": {"old": True},
        "canonical_statistical_model_summary": "old dataset result",
        "keep_this_setting": "project preference",
    }
    clear_dataset_analysis_state(state)
    assert "animal_blup_result" not in state
    assert "blup_ml_result" not in state
    assert "ml_benchmark_result_contract" not in state
    assert "canonical_statistical_model_summary" not in state
    assert state["keep_this_setting"] == "project preference"


def test_integrated_analysis_also_returns_standard_result_contract():
    from analysis_engine.standalone_pipeline import run_integrated_analysis
    df = synthetic_repeated_data()
    result = run_integrated_analysis(df, outcome="methane_signal", animal_id="animal_id",
                                     session_col="round", group_col=None, run_ml=False)
    assert validate_result_contract(result["result_contract"]) == []
    assert result["result_contract"]["analysis_type"] == "integrated_research_analysis"
    assert result["result_contract"]["provenance"]["n_animals"] == df.animal_id.nunique()


def test_grouped_classification_result_uses_standard_contract():
    from analysis_engine.validation import grouped_classification_result
    df = synthetic_repeated_data(n_animals=40)
    animal_class = {f"A{i:03d}": ("high" if i >= 20 else "low") for i in range(40)}
    df["emitter_class"] = df["animal_id"].map(animal_class)
    result = grouped_classification_result(df, "emitter_class", ["feed_intake", "weight"],
                                           "animal_id", n_splits=4, selected_models=["Logistic Regression"])
    assert validate_result_contract(result) == []
    assert result["validation"]["strategy"] == "StratifiedGroupKFold"
    assert "model_metrics" in result["tables"]


def test_shared_coefficient_table_handles_ols_gee_and_mixed_models():
    from analysis_engine.statistics import fit_ols, fit_gee, fit_mixedlm
    from analysis_engine.result_contracts import coefficient_table
    df = synthetic_repeated_data(n_animals=24)
    models = [
        fit_ols(df, "methane_signal", ["weight", "round"]),
        fit_gee(df, "methane_signal", ["weight", "round"], "animal_id"),
        fit_mixedlm(df, "methane_signal", ["weight", "round"], "animal_id"),
    ]
    for fitted in models:
        table = coefficient_table(fitted, alpha=.05)
        assert {"term", "estimate", "std_error", "p_value", "ci_lower", "ci_upper", "significant_at_alpha"}.issubset(table)
        assert len(table) >= 2
    mixed_table = coefficient_table(models[-1])
    assert "Group Var" not in mixed_table["term"].tolist()
