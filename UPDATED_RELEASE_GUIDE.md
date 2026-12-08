# Methane Phenotype Analytics — Updated Professional Release

**Build:** `2026.12.08-unified-analytical-engine-phase17`

## What changed

- Eight-section functional navigation with all 40 analysis pages plus the home page available directly under the relevant research area. The separate “Specialist Methods & Legacy Entry Points” catch-all section has been removed. Compatibility views remain labelled and accessible beside related core functions.
- A professional study overview with animal-level structure, repeated-animal counts, non-finite values, duplicate rows and recommended next steps.
- Canonical reliability engine in `analysis_engine/reliability.py` for subject–occasion panel construction, balanced-panel ICC, unbalanced long-format ICC(1,1), Bland–Altman agreement and within/between-subject variance.
- Existing `advanced.py` and `release6.py` function names retained as compatibility adapters so older pages and integrations continue to work.
- The former Page 07 repeatability interface is now a compatibility redirect; formal ICC, repeatability and agreement are maintained in Page 33.
- Page 08 uses the shared group-comparison service and defaults to animal-level aggregation when an animal ID is available.
- New project uploads retain original source bytes separately from canonical Parquet, with independent SHA-256 checksums and an authorized original-file download.
- Functional ownership audit and additional regression tests.
- Versioned common analysis-result contract for method, estimand, provenance, validation, diagnostics, tables, warnings and scientific caveats.
- Canonical descriptive statistics are now reused by the legacy metrics API and the integrated analysis workflow.
- Animal-level phenotypic BLUP extraction from the canonical random-intercept mixed model, with conditional uncertainty and shrinkage diagnostics.
- Guarded BLUP-to-ML proxy workflow embedded in the existing Unified Research Model Lab; no additional page/workspace was created.
- Guided eight-step pathway rewritten in plain language for non-technical users, with progress indicators tied to actual session results.

## Install and run (Windows PowerShell)

```powershell
cd Methane_Analysis_Dashboard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
$env:AUTH_MODE = "development"
streamlit run app.py
```

For local testing only, `AUTH_MODE=development` is acceptable. Do not expose development authentication on a public or institutional network. Configure the approved identity provider/reverse proxy before deployment.

## Existing cloud deployment

Before deploying the updated code to PostgreSQL/S3, back up the database and apply:

```bash
psql "$DATABASE_URL" -f database/migrations/004_original_source_storage.sql
```

The migration adds `datasets.source_storage_key`. New uploads write the canonical Parquet object and the original source object separately using the existing KMS encryption setting. Confirm IAM/KMS permissions allow both writes and authorized source retrieval. Configure S3 lifecycle/retention, versioning and audit logging according to institutional policy.

For local storage, the SQLite schema adds `source_storage_path` and `source_sha256` automatically when the local workspace opens. Back up the local metadata database and `data/local_workspace/` together.

## Test and audit commands

```bash
python -m compileall -q .
pytest -q
python tools/audit_functional_overlaps.py
```

The Phase 17 review environment did not have `pyarrow` or Streamlit installed. The Parquet-specific test file was excluded and live browser/Streamlit Cloud rendering could not be tested. In this environment, 240 tests passed with 9 existing numerical/model convergence warnings. Python compilation passed. Mixed-effects convergence warnings remain visible and must be reviewed rather than suppressed.

## Phase 17 — Unified Analytical Engine (8 December 2026)

- Shared calculations are exposed through the analysis service registry; descriptive summaries now use one canonical implementation.
- Core statistical, integrated and grouped-ML outputs carry a common versioned result envelope. Some specialist legacy pages still use backward-compatible result formats and have not yet been migrated.
- Animal BLUPs are phenotypic random-effect estimates only. Pedigree/genomic BLUP, heritability and genetic prediction are not implemented.
- The optional BLUP → ML flow predicts model-derived phenotypic BLUP proxies. It is not genomic prediction and requires external validation before any operational use.
- The Phase 16 sheep sample (1,740 rows; 595 animals) supported a converged random-intercept BLUP fit. Exploratory ML using recording duration, diurnality, feeding time and assessor did not show useful predictive performance (negative mean fold R² for tested Ridge and Extra Trees models).

## Important limitations

This release is a materially improved research dashboard and codebase, not a fully certified institutional production platform. The original study notebook/protocol is still required for scientific equivalence verification. The Celery worker and FastAPI analysis-run workflow remain scaffolds and need completion and integration testing. Apply database migration and verify cloud IAM/KMS/S3 behavior before production deployment.

## Updated research workflow navigation

The dashboard uses eight functional research groups. All 40 page files plus `app.py` are linked exactly once in the main navigation. Data import and QC sit under Data Preparation; phenotype exploration, comparison and evidence sit under Phenotype Discovery; modelling and explainability sit under Machine Learning; repeated-measure and emitter tools sit under Longitudinal & Emitter Analysis; advanced methods sit under Advanced Research; and scorecards, run history, comparisons and exports sit under Scientific Reporting. See `docs/PHASE17_HOTFIX2_NAVIGATION_ALIGNMENT_2026-12-08.md` for the change and validation.
