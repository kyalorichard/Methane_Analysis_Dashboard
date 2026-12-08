import numpy as np
import pandas as pd

from analysis_engine.methane_descriptive import (
    phenotype_catalog, duration_sensitivity_profile,
    within_between_variability, protocol_strata, scientific_interpretation,
)
from analysis_engine.phenotypes import derive_duration_normalised_phenotypes


def fixture():
    return pd.DataFrame({
        "AnimalID": ["A", "A", "A", "B", "B", "C", "C", "C"],
        "mean_methane": [10, 12, 11, 20, 21, 15, 16, 17],
        "AUC_full": [100, 120, 110, 200, 210, 150, 160, 170],
        "full_duration_sec": [100, 120, 110, 200, 210, 150, 160, 170],
        "n_eruct": [10, 12, 11, 20, 21, 15, 16, 17],
        "n_resp": [30, 32, 31, 40, 41, 35, 36, 37],
        "Assessor": ["X", "X", "Y", "X", "Y", "Y", "Y", "X"],
        "Round": ["R1", "R1", "R2", "R1", "R2", "R2", "R2", "R1"],
    })


def test_phenotype_catalog_and_derived_rates():
    d = derive_duration_normalised_phenotypes(fixture())
    cat = phenotype_catalog(d)
    assert "mean_methane" in cat.variable.tolist()
    assert "methane_rate_from_auc" in cat.variable.tolist()
    assert np.isclose(d.loc[0, "methane_rate_from_auc"], 1.0)
    assert "eruct_rate_per_min_recalc" in cat.variable.tolist()


def test_duration_sensitivity_retains_counts_and_reports_association():
    d = fixture()
    table, summary = duration_sensitivity_profile(d, "mean_methane", "full_duration_sec", "AnimalID")
    assert len(table) >= 2
    assert table.n_records.is_monotonic_decreasing
    assert summary["n_records"] == len(d)
    assert "spearman_rho" in summary


def test_within_between_variability_counts_repeated_animals():
    table, summary = within_between_variability(fixture(), "AnimalID", "mean_methane")
    assert summary["n_animals"] == 3
    assert summary["animals_with_repeats"] == 3
    assert len(table) == 3
    assert summary["rms_within_animal_sd"] > 0


def test_protocol_strata_includes_animal_counts():
    table = protocol_strata(fixture(), "mean_methane", "Assessor", "AnimalID")
    assert set(["n_records", "mean", "sd", "n_animals"]).issubset(table.columns)
    assert table.n_records.sum() == len(fixture())


def test_scientific_interpretation_is_cautious_and_auditable():
    _, duration = duration_sensitivity_profile(fixture(), "mean_methane", "full_duration_sec", "AnimalID")
    _, variability = within_between_variability(fixture(), "AnimalID", "mean_methane")
    protocol = protocol_strata(fixture(), "mean_methane", "Assessor", "AnimalID")
    notes = scientific_interpretation("mean_methane", duration, variability, protocol)
    joined = " ".join(notes).lower()
    assert "observational" in joined
    assert "not a substitute" not in joined  # the narrative does not overstate a model result
    assert "auc" in joined and "calibration" in joined
    assert "confounded" in joined
