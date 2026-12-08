# Research workflow navigation

The Streamlit sidebar uses eight functional research sections. Every analysis page appears exactly once, under the section that best matches the work performed. The former **SPECIALIST METHODS & LEGACY ENTRY POINTS** catch-all section has been removed. Advanced and compatibility tools remain accessible within the relevant functional section.

| Section | Main functionality | Page destinations |
|---|---|---|
| 1. Research workspace | Home, projects, guided workflow, readiness and integrated analysis | app, 00, 22, 23, 28 |
| 2. Data preparation & quality control | Import, variable mapping, data preparation, QC, protocol configuration and phenotype construction | 01b, 24, 01, 16, 19 |
| 3. Phenotype discovery & comparison | Descriptive analysis, candidate traits, group comparisons, PCA/clustering, validation and evidence scorecard | 02, 06, 08, 05, 21, 14 |
| 4. Statistical inference & reliability | Statistical/mixed models, animal phenotypic BLUPs, reliability, repeatability, allometry and equivalence | 03, 33, 07, 31, 13 |
| 5. Machine learning & model evaluation | Benchmarking, research model lab, explainability, external validation and conventional-vs-ML comparison | 04, 25, 34, 09, 38 |
| 6. Longitudinal & emitter analysis | Repeated-animal trajectories, emitter cohorts, persistence and transitions | 10, 18, 20 |
| 7. Advanced research methods | Advanced analytics, diagnostics, sensitivity, forecasting, harmonisation, workbench and model settings | 30, 32, 12, 37, 35, 17, 11, 36 |
| 8. Scientific reporting & outputs | Publication suite, analysis history, reports, exports and run comparisons | 27, 26, 15, 29 |

## Navigation and ownership rules

- The sidebar contains exactly the eight functional sections above.
- All 40 Streamlit page files and `app.py` are linked exactly once.
- Compatibility routes remain available beside the corresponding core function and are labelled as compatibility views where appropriate.
- Advanced methods remain in the Advanced Research section; they are not hidden behind a generic specialist menu.
- The landing page and guided workflow retain their standard eight-step research journey.
- This change reorganises navigation and page entry points only. It does not remove analytical functions or change statistical estimands, algorithms or data-processing logic.

## Validation

`tests/test_navigation_structure.py` and `tests/test_navigation_catalog.py` verify the eight sections, unique destinations, complete page coverage and functional placement of compatibility routes.
