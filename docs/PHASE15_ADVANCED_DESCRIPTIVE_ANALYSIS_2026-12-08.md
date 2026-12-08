# Phase 15 — Advanced Descriptive Analysis and Distribution

## Purpose
Expand the Descriptive Analysis workspace into a scientifically oriented exploratory phenotype profiling module while retaining distinct inferential, reliability and phenotype-validation workflows.

## User-facing capabilities
1. **Descriptive profile:** valid/missing/non-finite counts, missingness percentage, unique values, mean, SD, standard error, t-based confidence interval for the mean, coefficient of variation, median, normalised MAD, IQR, selected percentiles, range, skewness, excess kurtosis, and IQR/MAD screening flags.
2. **Distribution diagnostics:** histogram with density overlay and box summary, normal Q–Q plot, empirical CDF, Shapiro–Wilk and D’Agostino-Pearson test results where sample-size requirements are met, plus downloadable flagged observations.
3. **Stratified analysis:** group-specific record counts, mean and t interval, SD, median, quartiles, minimum/maximum, and violin/box visualisation.
4. **Correlation structure:** Pearson, Spearman or Kendall correlation matrix and pairwise complete sample sizes.
5. **Categorical composition:** frequency and percentage distributions for categorical fields.
6. **Analysis unit:** record-level or animal-level summaries using within-animal mean/median. Animal aggregation is explicitly an exploratory sensitivity view and does not replace mixed-effects/longitudinal analysis.

## Scientific safeguards
- Non-finite values are treated as unavailable for numeric summaries.
- Shapiro-Wilk is capped at a deterministic random sample of 5,000 observations to avoid relying on unstable large-n p-values and library warnings.
- Normality tests are labelled as diagnostics, not model-selection gates or phenotype validity tests.
- IQR and MAD flags are screening indicators only. No records are automatically deleted, winsorised or transformed.
- Record-level intervals and tests are explicitly cautioned when repeated measurements from the same animal are present.
- Correlations use pairwise complete observations; pairwise sample sizes are displayed.
- Existing `phenotype_validation.distribution_diagnostics` remains the canonical source for core phenotype shape diagnostics; this module adds normality test summaries and exploratory presentation rather than duplicating the core estimator.

## Validation
- New unit tests: 5 passed.
- Full available suite: 222 passed, 9 warnings.
- Dataset-format tests requiring PyArrow were excluded because PyArrow is unavailable in the audit environment.
- Python compilation passed for the updated analysis module and Streamlit page.
- Live browser/Streamlit Cloud interaction was not tested in this environment.

## Interpretation notes
For reasonably symmetric phenotypes, mean and SD may be useful; for skewed or heavy-tailed phenotypes, median and IQR are generally more representative. The coefficient of variation is not meaningful when the mean is zero or near zero and should be interpreted cautiously for outcomes with arbitrary zero points or negative values. Distributional shape alone does not determine the correct model: animal clustering, time, protocol, batch, diet, measurement duration and study design remain important.
