"""Simplified primary navigation for an end-to-end research journey.

All pages remain reachable exactly once. Overlapping and legacy pages are placed
in a specialist compatibility group and are not promoted as primary workspaces.
"""
from __future__ import annotations

PRIMARY_NAVIGATION_GROUPS = (
    ("01 · RESEARCH WORKSPACE", (
        ("Research home & next steps", "app.py", "🏠"),
        ("Guided end-to-end workflow", "pages/22_Guided_Research_Workflow.py", "🧭"),
        ("Projects & datasets", "pages/00_Project_Workspace.py", "🗂️"),
    )),
    ("02 · DATA PREPARATION", (
        ("Data preparation studio", "pages/24_Data_Preparation_Studio.py", "🧹"),
        ("Species & measurement protocol", "pages/16_Species_Protocol_Configuration.py", "🐑"),
        ("Build methane phenotypes", "pages/19_Custom_Phenotype_Builder.py", "🧬"),
    )),
    ("03 · PHENOTYPE DISCOVERY", (
        ("Descriptive analysis & distributions", "pages/02_Descriptive_Analysis.py", "📊"),
        ("Phenotype validation & evidence", "pages/21_Phenotype_Validation.py", "✅"),
    )),
    ("04 · STATISTICAL INFERENCE", (
        ("Statistical models, mixed effects & animal BLUPs", "pages/03_Statistical_Models.py", "📐"),
        ("Reliability & measurement agreement", "pages/33_Reliability_and_Agreement.py", "📏"),
    )),
    ("05 · MACHINE LEARNING", (
        ("Unified Research Model Lab", "pages/34_Advanced_ML_Explainability.py", "🤖"),
    )),
    ("06 · LONGITUDINAL & EMITTER ANALYSIS", (
        ("Animal trajectories & repeated rounds", "pages/10_Longitudinal_Analysis.py", "📉"),
        ("Emitter tracking & persistence", "pages/20_Longitudinal_Emitter_Tracking.py", "🔁"),
    )),
    ("07 · ADVANCED RESEARCH", (
        ("Advanced research analytics", "pages/30_Advanced_Research_Analytics.py", "🧪"),
        ("Research diagnostics & methods", "pages/32_Research_Diagnostics_and_Methods.py", "⚙️"),
        ("Analysis & model settings", "pages/36_Analysis_Model_Settings.py", "⚙️"),
    )),
    ("08 · SCIENTIFIC REPORTING", (
        ("Scientific publication & reporting", "pages/27_Scientific_Publication_Suite.py", "📚"),
        ("Analysis history & comparison", "pages/26_Analysis_Run_History.py", "🕘"),
    )),
)

SPECIALIST_NAVIGATION_GROUP = ("SPECIALIST METHODS & LEGACY ENTRY POINTS", (
    ("Research readiness & recommendations", "pages/28_Research_Intelligence.py", "🧭"),
    ("Data import & variable mapping", "pages/01b_Data_Import_and_Mapping.py", "📥"),
    ("Central Data Quality & QC Centre", "pages/01_Data_Quality_QC_Centre.py", "🧹"),
    ("Candidate phenotype analysis", "pages/06_Phenotype_Analysis.py", "🔬"),
    ("Quick reports & exports", "pages/15_Reports_Exports.py", "📄"),
    ("Integrated analysis centre", "pages/23_Integrated_Analysis_Centre.py", "🧪"),
    ("PCA & phenotype clustering", "pages/05_Clustering_PCA.py", "🧩"),
    ("Group comparisons", "pages/08_Group_Comparisons.py", "⚖️"),
    ("Equivalence analysis", "pages/13_Equivalence_Analysis.py", "↔️"),
    ("Allometry & advanced inference", "pages/31_Advanced_Inference.py", "📈"),
    ("Sensitivity & robustness", "pages/12_Sensitivity_Robustness.py", "🛡️"),
    ("Multi-study harmonisation & meta-analysis", "pages/35_Multi_Study_Harmonisation_Meta_Analysis.py", "🌐"),
    ("Time-series forecasting", "pages/37_Time_Series_Forecasting.py", "📆"),
    ("Compare analysis runs", "pages/29_Analysis_Comparison.py", "🧾"),
    ("Phenotype evidence scorecard", "pages/14_Phenotype_Scorecard.py", "🏅"),
    ("Emitter cohort reports", "pages/18_Low_High_Emitter_Reports.py", "↕️"),
    ("Legacy ML benchmarking", "pages/04_ML_Benchmarking.py", "📈"),
    ("Specialist explainability", "pages/09_Explainability.py", "🔎"),
    ("Legacy classification & model lab", "pages/25_Research_Model_Lab.py", "🧬"),
    ("Repeatability compatibility route", "pages/07_Repeatability_Reliability.py", "🔁"),
    ("Advanced scientific workbench", "pages/17_Scientific_Analysis_Workbench.py", "🧰"),
    ("Advanced nonlinear analysis (legacy)", "pages/11_Advanced_Analysis.py", "🧮"),
    ("Matched conventional vs ML comparison", "pages/38_Conventional_vs_ML_Comparison.py", "⚖️"),
))


def navigation_targets(include_specialist: bool = True) -> list[str]:
    groups = list(PRIMARY_NAVIGATION_GROUPS)
    if include_specialist: groups.append(SPECIALIST_NAVIGATION_GROUP)
    return [target for _, links in groups for _, target, _ in links]
