# Phase 14 — Professional Review and Workspace Persistence

**Baseline:** Phase 13 Functional Consistency release  
**Review / implementation date:** 8 December 2026  
**Scope:** Full source inventory, workflow ownership, project/dataset lifecycle, browser-refresh recovery, validation and deployment risks.

## Executive assessment

The Phase 13 dashboard has a substantial research feature set and a clearer eight-stage navigation structure. The most important user-facing defect found in this pass was that the selected project and dataset existed partly in Streamlit session state. A browser refresh creates a new session, so the active DataFrame was not rehydrated automatically even when the dataset had previously been saved to project storage. The sidebar also allowed temporary uploads without making their non-persistent status sufficiently explicit.

Phase 14 adds an authorized project/dataset restoration path and makes the distinction between temporary uploads and saved project datasets explicit. It also adds project-aware dataset selection to the common sidebar so the same behaviour is available across the multipage application.

## Changes implemented

### 1. Refresh-safe active project and dataset selection

- Added `platform_core/workspace_session.py` as the shared restoration contract.
- The active project and saved dataset identifiers are carried in the browser URL as `project_id` and `dataset_id`; dataset contents are never placed in the URL.
- On every page render, the common sidebar reads those identifiers and asks the selected storage backend to authorize and load the project and dataset.
- The restore path rehydrates the DataFrame, raw snapshot, species, variable-role mapping, measurement protocol, dataset profile, active dataset ID and fingerprint.
- Stale variable mappings whose source columns no longer exist are discarded; valid user mappings are retained and missing roles are filled using the species adapter.
- The same storage authorization checks are used on local and cloud backends. Invalid or unauthorized identifiers do not bypass tenant/project access controls.
- Project and saved-dataset selectors are available in the shared sidebar. The most recent saved dataset is the default when a project is first selected without a dataset pointer.

### 2. Temporary versus persistent uploads

- The home-page sidebar upload is now explicitly labelled as temporary and session-only.
- If a project is active, the user can save the uploaded data to that project. The action stores original bytes and the canonical Parquet analysis copy, persists species/variable mapping/protocol metadata, marks the dataset active and writes the project/dataset selection to the URL.
- Repeated reruns do not re-import the same sidebar upload over an already active saved dataset.
- Project Workspace uploads now activate the saved dataset immediately and persist its variable mapping and measurement protocol.
- A duplicate-upload guard prevents accidental repeated saves of the same file with the same protocol in one session.

### 3. Deployment and storage clarity

- Local SQLite and dataset directories now resolve from the application root by default, rather than depending on the process working directory. Explicit environment paths remain supported.
- Project Workspace now warns that local SQLite/filesystem storage requires a persistent volume. A browser refresh can restore data from local storage, but a host that replaces ephemeral containers can still lose local files.
- Durable production deployment should use the PostgreSQL + S3 backend or a verified persistent volume, with tested backups and restore procedures.
- No change was made to the cloud storage contract or database schema.

## Whole-dashboard review findings

### Structure and workflow consistency

- 40 Streamlit page files are retained.
- Primary navigation remains organised into eight research workflow groups, with specialist/legacy pages separated.
- The functional ownership audit identifies shared reliability estimators and compatibility adapters. Balanced-panel ICC, unbalanced long-format ICC(1,1), paired Bland–Altman and long-format Bland–Altman remain distinct where their estimands/data structures differ.
- Group comparison logic is shared by multiple interfaces; those interfaces still need to communicate their analysis unit clearly.
- Allometry retains separate covariate-adjusted and two-variable model variants; these should not be merged without methodological justification.

### Duplication and service boundaries

- Exact AST duplicate function groups: 0 across the audited `analysis_engine` and `pages` scope.
- The exact-match audit found 211 unique top-level function bodies. This does not prove the absence of semantic duplication.
- The shared service registry exists, but some pages still import analytical functions directly. Continue migrating common computations to named services with typed result contracts and parity tests.
- Keep UI-specific orchestration in pages; keep estimators, data transformations and validation logic in analytical services.

### State, reproducibility and scientific governance

- Dataset-level state now has a common restore path, but other state remains session-scoped, including some QC working decisions, model outputs and temporary selections. Persist only decisions/results that are intended to be reproducible, with project, dataset fingerprint, configuration and timestamps.
- The model registry remains local SQLite/filesystem in this release; it is not yet a durable shared registry for multi-instance cloud deployment.
- The central settings schema is broad. Settings consumption should continue to be verified by engine-level tests rather than relying only on static string-reference audits.
- Mixed-model and forecasting convergence warnings remain scientifically important. A successful test run does not imply convergence or reliable inference for every fitted dataset.

### User experience and professional polish

- Preserve one canonical workflow for each research task; specialist routes should state why their method differs.
- Add a common page-level status header showing project, saved dataset, species, data fingerprint and persistence state.
- Standardise page subtitles, input labels, help text, empty states, validation errors and download naming.
- Avoid broad silent exception handling; surface actionable messages and log diagnostic details without exposing secrets.
- Add an end-to-end browser acceptance suite covering project creation, upload, save, navigation, refresh, dataset switch, project switch and logout/login.

## Verification

- `python -m compileall -q .`: passed.
- `pytest -q --ignore=tests/test_dataset_formats.py`: **217 passed, 9 warnings**.
- Focused workspace restoration, project workspace and navigation tests: **15 passed** before the final full-suite run.
- Exact duplicate audit: **0 exact duplicate groups / 211 unique function bodies**.
- Functional ownership audit completed; its output is a static inventory, not proof of numerical equivalence.
- Settings-reference audit completed: 133 configured setting paths inventoried; 104 have direct source-reference hits. Dynamic dictionary-based consumption means this static count must not be interpreted as 29 confirmed unused settings.
- Dataset-format tests were excluded because PyArrow is not installed in this audit runtime.
- A live Streamlit browser test, production PostgreSQL/S3 test, hosting restart test and real-user multi-session test were not available in this environment.

## Important deployment note

The browser URL now preserves the active project and saved dataset selection. The application must still be configured with durable storage. Local mode writes to SQLite and the filesystem under `data/local_workspace/` by default; use a persistent mounted volume or configure `PROJECT_STORAGE_BACKEND=cloud`, `DATABASE_URL` and `S3_BUCKET` for durable production storage. Back up the metadata database and object store.

## Recommended next engineering priorities

1. Add browser-level regression tests for refresh and project switching.
2. Move remaining shared computations behind the service registry and define typed result contracts.
3. Persist approved QC decisions and analysis outputs as project-scoped artifacts with dataset/configuration fingerprints.
4. Move model registry metadata and artifacts to durable shared storage before multi-instance deployment.
5. Standardise convergence diagnostics and uncertainty reporting across mixed models and forecasts.
6. Add a production deployment health panel for database, object storage, backup status and app version.
