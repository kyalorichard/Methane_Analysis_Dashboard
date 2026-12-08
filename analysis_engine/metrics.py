"""Compatibility metrics API backed by the canonical descriptive engine."""
import pandas as pd


def dataset_profile(df):
    return {"n_records":int(len(df)),"n_variables":int(df.shape[1]),
            "missing_percent":float(df.isna().mean().mean()*100),
            "duplicate_rows":int(df.duplicated().sum())}


def descriptive_table(df, columns):
    """Backward-compatible entry point to the canonical advanced descriptive statistics."""
    from .advanced_descriptive import descriptive_statistics
    return descriptive_statistics(df, columns)
