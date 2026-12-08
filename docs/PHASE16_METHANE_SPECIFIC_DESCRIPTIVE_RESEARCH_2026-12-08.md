# Phase 16 — Methane-specific descriptive research diagnostics

Date: 2026-12-08  
Baseline: Phase 15 advanced descriptive/distribution release

## Scope delivered

The Descriptive Analysis page now includes a dedicated **Methane research profile** workspace with five components:

1. **Phenotype-domain profiling** — identifies available variables in methane concentration/signal, AUC/integrated signal, AUC-derived rate candidates, eructation frequency/rate, and respiration frequency/rate. Duration-normalised count variables are derived using the existing `derive_duration_normalised_phenotypes` implementation.
2. **Recording-duration sensitivity** — reports phenotype summaries across minimum-duration thresholds, retained record/animal counts, and a Spearman association between duration and outcome. Thresholds are data-derived quartiles; users should not treat them as validated exclusion rules.
3. **Within-/between-animal variability** — produces animal-specific record counts, means, medians and within-animal SDs, alongside the SD of animal means and root-mean-square within-animal SD.
4. **Batch/protocol stratification** — summarises outcomes by available assessor, round, feeding time, diurnality, description, membership, dataset, date or log-day variables. These are unadjusted descriptive strata, not causal effects.
5. **Automated scientific interpretation** — emits rule-based narrative statements from observed summaries, with explicit cautions on repeated measures, duration, confounding, AUC units and calibration. No generative model is used.

## Implementation

- New reusable module: `analysis_engine/methane_descriptive.py`.
- Updated page: `pages/02_Descriptive_Analysis.py`.
- New tests: `tests/test_methane_descriptive.py`.
- Reuses existing phenotype derivation, descriptive-statistics and plotting functions where appropriate.
- All analysis functions are non-destructive; no records are removed or winsorised.

## Scientific interpretation safeguards

- AUC divided by duration is not called an emission rate unless the source units, instrument calibration and integration procedure justify that physical interpretation.
- Duration associations are observational; changing minimum-duration thresholds changes the analysed sample.
- Between- and within-animal summaries are descriptive and do not replace a fitted variance-components model or mixed-effects model.
- Protocol strata are unadjusted and may be confounded by animal, site, diet, date, session or measurement order.
- The automated narrative is transparent rule-based text and must be reviewed against the study protocol before publication.

## Validation

- New module/page/test compile check: passed.
- New unit tests: 5 passed.
- Full available suite: 227 passed, 9 warnings (`pytest -q --ignore=tests/test_dataset_formats.py`).
- Real sheep methane dataset smoke test: 1,740 records, 595 animals, 18 catalogue variables; duration sensitivity, animal variability, assessor strata and interpretation executed for four outcomes.
- Streamlit runtime/browser rendering was not tested because Streamlit is not installed in the local audit environment.
- Dataset-format tests requiring PyArrow remain excluded, consistent with the Phase 15 environment limitation.

## Next scientific step

For adjusted batch/protocol inference and formal variance decomposition, fit pre-specified mixed-effects models with animal random effects and scientifically justified fixed effects (e.g., round, assessor, feeding time, diurnality and measurement date). Check estimability, confounding, sparse levels, residual assumptions and convergence before reporting adjusted effects.
