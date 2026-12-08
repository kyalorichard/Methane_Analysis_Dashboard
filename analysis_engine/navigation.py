"""Functional navigation for the methane phenotype research workflow.

Every analysis page is placed under the main research section that best matches
its purpose. Compatibility and specialist tools remain discoverable beside the
related core workflow instead of being isolated in a catch-all menu.
"""
from __future__ import annotations

PRIMARY_NAVIGATION_GROUPS = (
    ("01 · RESEARCH WORKSPACE", (
        ("Research home & next steps", "app.py", "🏠"),
        ("Guided end-to-end workflow", "pages/22_Guided_Research_Workflow.py", "🧭"),
        ("Projects & datasets", "pages/00_Project_Workspace.py", "🗂️"),
        ("Research readiness & recommendations", "pages/28_Research_Intelligence.py", "🧭"),
        ("Integrated analysis centre", "pages/23_Integrated_Analysis_Centre.py", "🧪"),
    )),
    ("02 · DATA PREPARATION & QUALITY CONTROL", (
        ("Data import & variable mapping", "pages/01b_Data_Import_and_Mapping.py", "📥"),
        ("Data preparation studio", "pages/24_Data_Preparation_Studio.py", "🧹"),
        ("Data Quality & QC Centre", "pages/01_Data_Quality_QC_Centre.py", "🧪"),
        ("Species & measurement protocol", "pages/16_Species_Protocol_Configuration.py", "🐑"),
        ("Build methane phenotypes", "pages/19_Custom_Phenotype_Builder.py", "🧬"),
    )),
    ("03 · PHENOTYPE DISCOVERY & COMPARISON", (
        ("Descriptive analysis & distributions", "pages/02_Descriptive_Analysis.py", "📊"),
        ("Candidate phenotype analysis", "pages/06_Phenotype_Analysis.py", "🔬"),
        ("Group comparisons", "pages/08_Group_Comparisons.py", "⚖️"),
        ("PCA & phenotype clustering", "pages/05_Clustering_PCA.py", "🧩"),
        ("Phenotype validation & evidence", "pages/21_Phenotype_Validation.py", "✅"),
        ("Integrated phenotype evidence scorecard", "pages/14_Phenotype_Scorecard.py", "🏅"),
    )),
    ("04 · STATISTICAL INFERENCE & RELIABILITY", (
        ("Statistical models, mixed effects & animal BLUPs", "pages/03_Statistical_Models.py", "📐"),
        ("Reliability & measurement agreement", "pages/33_Reliability_and_Agreement.py", "📏"),
        ("Repeatability & reliability (compatibility view)", "pages/07_Repeatability_Reliability.py", "🔁"),
        ("Allometry & nonlinear inference", "pages/31_Advanced_Inference.py", "📈"),
        ("Equivalence analysis", "pages/13_Equivalence_Analysis.py", "↔️"),
    )),
    ("05 · MACHINE LEARNING & MODEL EVALUATION", (
        ("Model benchmarking & nested validation", "pages/04_ML_Benchmarking.py", "📈"),
        ("Research model lab", "pages/25_Research_Model_Lab.py", "🧬"),
        ("Explainability & external validation", "pages/34_Advanced_ML_Explainability.py", "🤖"),
        ("Variable importance & explainability", "pages/09_Explainability.py", "🔎"),
        ("Conventional vs ML comparison", "pages/38_Conventional_vs_ML_Comparison.py", "⚖️"),
    )),
    ("06 · LONGITUDINAL & EMITTER ANALYSIS", (
        ("Animal trajectories & repeated rounds", "pages/10_Longitudinal_Analysis.py", "📉"),
        ("Emitter cohort classification & reports", "pages/18_Low_High_Emitter_Reports.py", "↕️"),
        ("Emitter tracking, persistence & transitions", "pages/20_Longitudinal_Emitter_Tracking.py", "🔁"),
    )),
    ("07 · ADVANCED RESEARCH METHODS", (
        ("Advanced research analytics", "pages/30_Advanced_Research_Analytics.py", "🧪"),
        ("Research diagnostics & methods", "pages/32_Research_Diagnostics_and_Methods.py", "⚙️"),
        ("Sensitivity & robustness", "pages/12_Sensitivity_Robustness.py", "🛡️"),
        ("Forecasting & time-series analysis", "pages/37_Time_Series_Forecasting.py", "📆"),
        ("Multi-study harmonisation & meta-analysis", "pages/35_Multi_Study_Harmonisation_Meta_Analysis.py", "🌐"),
        ("Advanced scientific workbench", "pages/17_Scientific_Analysis_Workbench.py", "🧰"),
        ("Advanced nonlinear analysis (compatibility view)", "pages/11_Advanced_Analysis.py", "🧮"),
        ("Analysis & model settings", "pages/36_Analysis_Model_Settings.py", "⚙️"),
    )),
    ("08 · SCIENTIFIC REPORTING & OUTPUTS", (
        ("Scientific publication suite", "pages/27_Scientific_Publication_Suite.py", "📚"),
        ("Analysis run history", "pages/26_Analysis_Run_History.py", "🕘"),
        ("Reports, tables & exports", "pages/15_Reports_Exports.py", "📄"),
        ("Compare analysis runs", "pages/29_Analysis_Comparison.py", "🧾"),
    )),
)


def navigation_targets() -> list[str]:
    """Return every registered page exactly once, in visible menu order."""
    return [target for _, links in PRIMARY_NAVIGATION_GROUPS for _, target, _ in links]
