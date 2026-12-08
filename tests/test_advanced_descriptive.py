import numpy as np
import pandas as pd

from analysis_engine.advanced_descriptive import (
    descriptive_statistics, distribution_tests, grouped_distribution,
    correlation_matrix, aggregate_to_animal, categorical_frequency,
)


def test_descriptive_statistics_tracks_missing_and_robust_spread():
    df = pd.DataFrame({"x": [1, 2, 3, 4, 100, np.nan, np.inf]})
    out = descriptive_statistics(df, ["x"]).iloc[0]
    assert out.n_total == 7
    assert out.n_valid == 5
    assert out.n_missing_or_nonfinite == 2
    assert out["median"] == 3
    assert out["iqr"] == 2
    assert out["iqr_flag_n"] == 1
    assert out["mean_ci_lower"] < out["mean"] < out["mean_ci_upper"]


def test_distribution_tests_handles_constant_and_small_samples():
    small = distribution_tests(pd.Series([1.0, 2.0]))
    assert small["n"] == 2
    assert np.isnan(small["shapiro_p"])
    constant = distribution_tests(pd.Series([3.0] * 10))
    assert np.isnan(constant["dagostino_p"])


def test_distribution_tests_reports_large_sample_shapiro_cap():
    x = pd.Series(np.random.default_rng(10).normal(size=5200))
    out = distribution_tests(x)
    assert out["shapiro_n_tested"] == 5000
    assert 0 <= out["shapiro_p"] <= 1


def test_grouped_distribution_and_pairwise_n():
    df = pd.DataFrame({"group": ["a", "a", "b", "b"], "x": [1, 2, 3, np.nan], "y": [2, 4, 6, 8]})
    grouped = grouped_distribution(df, "group", "x")
    assert grouped.set_index("group").loc["a", "n_records"] == 2
    corr, counts = correlation_matrix(df, ["x", "y"], method="spearman")
    assert counts.loc["x", "y"] == 3
    assert np.isfinite(corr.loc["x", "y"])


def test_animal_aggregation_and_categorical_frequency():
    df = pd.DataFrame({"AnimalID": ["A", "A", "B"], "x": [1, 3, 5], "breed": ["x", "x", None]})
    animal = aggregate_to_animal(df, "AnimalID", ["x"], "mean")
    assert len(animal) == 2
    assert animal.set_index("AnimalID").loc["A", "x"] == 2
    assert animal.set_index("AnimalID").loc["A", "breed"] == "x"
    freq = categorical_frequency(df, "breed")
    assert freq["n"].sum() == 3
    assert np.isclose(freq["percent"].sum(), 100)


def test_extended_descriptive_statistics_reuses_canonical_shape_diagnostics():
    from analysis_engine.phenotype_validation import distribution_diagnostics
    from analysis_engine.metrics import descriptive_table
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 50.0, np.inf, np.nan]})
    extended = descriptive_statistics(df, ["x"]).iloc[0]
    canonical = distribution_diagnostics(pd.DataFrame({"x": df.x.replace([np.inf, -np.inf], np.nan)}), "x")
    compatibility = descriptive_table(df, ["x"]).iloc[0]
    assert extended["mean"] == canonical["mean"]
    assert extended["skewness"] == canonical["skewness"]
    assert extended["iqr_flag_n"] == canonical["iqr_outlier_n"]
    assert compatibility["mean"] == extended["mean"]
