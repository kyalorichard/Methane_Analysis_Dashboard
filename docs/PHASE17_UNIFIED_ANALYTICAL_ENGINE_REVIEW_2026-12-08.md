# Phase 17 — Unified Analytical Engine and End-to-End Usability Review

## Scope
Review the Phase 16 dashboard for shared calculations, result formats, model validation, animal BLUP/ML integration, duplicated entry points and usability for non-technical researchers.

## Findings from the Phase 16 source
- 40 Streamlit page files existed (plus the `app.py` landing page).
- A syntax-tree audit found no exact duplicate Python function bodies across the pages and analysis engine (0 exact duplicates among 234 function definitions).
- This does **not** mean there was no duplication: the navigation exposed overlapping workspaces for ML benchmarking, explainability, conventional-vs-ML comparison, classification/model lab, and repeatability/reliability.
- The code already contained a service registry and canonical mixed-model/reliability services, but several analysis pages still called implementation functions directly or returned unrelated result structures.
- No animal BLUP extraction service or genomic/pedigree animal model was implemented. Existing repeatability was correctly documented as distinct from heritability.
- All 40 page files are retained to avoid silently removing specialist capabilities; overlapping legacy entry points have been removed from the default navigation and placed behind the specialist methods group where appropriate.

## Phase 17 implementation
1. Added `analysis_engine.result_contracts` with a versioned result envelope covering method, estimand, status, provenance, validation, diagnostics, tables, warnings, caveats and parameters.
2. Expanded the service registry to expose canonical phenotype diagnostics, descriptive statistics, grouped summaries, correlation, aggregation and categorical-frequency functions. The legacy `metrics.descriptive_table` API now delegates to the canonical advanced descriptive engine, removing a second summary calculation path.
3. Added `analysis_engine.validation` wrappers for standardised animal-grouped regression/classification result records. The existing Unified Research Model Lab now stores the common result envelope alongside its backward-compatible metric tables. Conventional model results and the integrated analysis centre also expose the same result envelope. Existing estimator return contracts remain backward compatible.
4. Added `analysis_engine.blup` to extract animal-level conditional random-intercept BLUPs from the existing canonical mixed-effects engine. Output includes animal effect, conditional variance/SE, model-based conditional reliability and record count.
5. Added a guarded BLUP-to-ML bridge. It creates one row per animal, rejects animal IDs, BLUP outputs and variables already used as fixed effects, and evaluates models with animal-grouped cross-validation.
6. Embedded BLUP extraction in the existing Statistical Models page and the optional BLUP→ML workflow inside the existing Unified Research Model Lab. No new workspace page was created.
7. Added the same result envelope to the existing Integrated Analysis Centre output, without changing its established tables/summary/manifest interface.
8. Replaced the broad primary navigation with eight sequential user-facing workflow groups (18 primary destinations). The remaining 23 destinations are reachable in a collapsed specialist/legacy section. All 40 page files plus `app.py` are reachable exactly once.
9. Reworked the Guided Research Workflow into a plain-language eight-step path with direct actions, short explanations and a non-technical usage guide. The Data Preparation Studio now links directly to mapping and central QC.

## Scientific interpretation safeguards
- These random-intercept BLUPs are **phenotypic conditional random-effect estimates**, not genetic estimated breeding values.
- No pedigree relationship matrix or genomic relationship matrix is used. Do not use these values as genetic merit or for selection.
- The ML bridge predicts model-derived phenotypic BLUP proxies. Its scores are not genetic prediction accuracy, heritability or external validation of breeding values.
- Fixed effects from the BLUP model are excluded from the BLUP→ML predictor choices to reduce circular target reconstruction.
- Animal-level grouped CV keeps each animal in one fold. External validation by independent herd/site/cohort remains advisable.

## Validation status
- Added tests for result contracts, BLUP extraction, one-row-per-animal outputs, fixed-effect exclusion, grouped ML validation and unique/compact navigation.
- Source-level duplicate audit: zero exact duplicate function bodies among 244 function definitions across page and engine Python files. Navigation destinations are unique and every page is reachable exactly once.
- The older repeatability page is now a compatibility redirect to the canonical Reliability & Agreement workspace. Older ML/model pages that previously redirected remain compatibility routes. The specialist section still includes a few broader or overlapping legacy views (notably the Integrated Analysis Centre); these are kept separate from the primary path because they provide an orchestrated all-in-one run or specialist method. Further retirement requires user acceptance review to avoid removing capabilities inadvertently.
- Local validation: 237 tests passed, 9 warnings. Python compilation passed. The Phase 16 sheep sample (1,740 rows, 595 animals) supported a converged `mean_methane` random-intercept BLUP fit with 595 animal estimates.
- An exploratory BLUP-proxy ML smoke test using recording duration, diurnality, feeding time and assessor yielded negative mean fold R² for Ridge (-0.021) and Extra Trees (-0.191); these predictors did not demonstrate useful prediction in this sample. This is not a genetic prediction result.
- Streamlit runtime/browser validation must be completed in the deployment environment because Streamlit is not installed in the local test environment. Dataset-format tests were excluded because PyArrow is not installed.
- The current release does not implement genetic evaluation, genomic BLUP (GBLUP), pedigree BLUP, heritability or genomic prediction. Those require relationship data and a dedicated animal-model design.

## Remaining work before production sign-off
- Validate the Streamlit multipage navigation and session-state behaviour in the deployed app.
- Review all specialist page workflows with representative users to confirm there are no hidden duplicate controls or confusing cross-links.
- Add a true genetic evaluation module only after pedigree/genotype data contracts, relationship matrices, connectedness and population structure are available.


## Hotfix 2 — Functional navigation alignment (8 December 2026)

Following the Phase 17 release, all 40 analysis pages were redistributed across the eight main functional research sections. The separate “SPECIALIST METHODS & LEGACY ENTRY POINTS” menu was removed. Data import/QC, phenotype discovery, statistical inference, machine learning, longitudinal/emitter analysis, advanced methods and scientific reporting now expose their related tools together. Compatibility pages remain accessible beside the relevant function and are labelled where appropriate. This is a navigation-only change; analysis logic and statistical methods were not modified.

Validation for Hotfix 2: Python compilation passed; 240 tests passed with 9 existing numerical/model convergence warnings; all 41 destinations (40 pages plus `app.py`) are linked exactly once. Live Streamlit browser rendering was not available in this environment.
