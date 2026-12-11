import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

from analysis_engine.ui import (
    header, get_data, get_roles, numeric_cols, style_plotly,
    render_sidebar_navigation,
)
from analysis_engine.phenotypes import derive_duration_normalised_phenotypes
from analysis_engine.methane_descriptive import (
    phenotype_catalog, duration_sensitivity_profile, within_between_variability,
    protocol_strata, scientific_interpretation,
)
from analysis_engine.service_registry import get_service

distribution_diagnostics = get_service("phenotype_validation")
descriptive_statistics = get_service("descriptive_statistics")
distribution_tests = get_service("distribution_tests")
grouped_distribution = get_service("grouped_distribution")
correlation_matrix = get_service("correlation_matrix")
aggregate_to_animal = get_service("animal_level_aggregation")
categorical_frequency = get_service("categorical_frequency")

render_sidebar_navigation()
header(
    "Descriptive analysis & distribution",
    "Advanced phenotype profiling, distribution diagnostics, stratified summaries and exploratory associations.",
)
df = get_data()
roles = get_roles(df) or {}
animal_candidates = [c for c in df.columns if c.lower() in {"animalid", "animal_id", "animal", "animal id", "tag_id"}]
animal_col = roles.get("animal_id") if roles.get("animal_id") in df.columns else (animal_candidates[0] if animal_candidates else None)
# A numeric animal identifier is a key, not a biological phenotype.
nums = [c for c in numeric_cols(df) if c != animal_col]
if not nums:
    st.info("No numeric phenotype variables are available after excluding the animal identifier. Check variable mapping and data preparation.")
    st.stop()

with st.expander("Analysis unit and interpretation", expanded=True):
    unit_options = ["Record-level observations"]
    if animal_col:
        unit_options.append("Animal-level summaries (one row per animal)")
    unit = st.radio("Unit of descriptive analysis", unit_options, horizontal=True,
                    help="Record-level summaries describe all measurement records. Animal-level summaries aggregate repeated records within animal and are useful as a sensitivity view.")
    agg_method = "mean"
    if unit.startswith("Animal-level"):
        agg_method = st.selectbox("Within-animal aggregation", ["mean", "median"],
                                  help="This aggregation is exploratory; it does not replace mixed-effects or longitudinal models.")

analysis_df = df.copy()
if unit.startswith("Animal-level"):
    analysis_df = aggregate_to_animal(df, animal_col, nums, agg_method)
    st.info(f"Using {len(analysis_df):,} animals from {len(df):,} original records. Each animal contributes one aggregated value per selected phenotype.")
else:
    if animal_col:
        repeated = int(df[animal_col].nunique(dropna=True))
        st.caption(f"Record-level dataset: {len(df):,} rows across {repeated:,} identified animals. Records within an animal may be correlated; record-level confidence intervals and tests are descriptive and should not be interpreted as independent-animal inference.")

selected = st.multiselect("Numeric phenotypes / variables", nums, default=nums[:min(8, len(nums))], key="desc_vars")
if not selected:
    st.info("Select at least one numeric variable to continue.")
    st.stop()

summary_tab, dist_tab, group_tab, corr_tab, categorical_tab, methane_research_tab = st.tabs([
    "Descriptive profile", "Distribution diagnostics", "Stratified analysis",
    "Correlation structure", "Categorical composition", "Methane research profile",
])

with summary_tab:
    st.subheader("Distribution-aware descriptive statistics")
    confidence_label = st.selectbox("Confidence interval level for mean", ["90%", "95%", "99%"], index=1)
    confidence = int(confidence_label.rstrip("%")) / 100
    summary = descriptive_statistics(analysis_df, selected, confidence=confidence)
    st.session_state["descriptive_analysis_completed"] = True
    st.dataframe(summary, use_container_width=True, hide_index=True)
    st.download_button("Download full descriptive profile (CSV)", summary.to_csv(index=False),
                       "advanced_descriptive_profile.csv", mime="text/csv")
    st.caption("Mean confidence intervals use the t distribution. CV is reported only when the mean is non-zero and should be interpreted primarily for ratio-scale variables with a meaningful zero. MAD is scaled to be comparable to a normal-distribution SD. IQR/MAD flags are screening indicators, not grounds for automatic exclusion.")
    st.markdown("**Recommended interpretation**")
    st.write("Report valid n and missingness alongside centre and spread. Use mean ± SD for reasonably symmetric distributions; median and IQR for skewed or heavy-tailed distributions. Consider measurement duration, animal clustering, batch, diet and repeated sessions before interpreting between-animal differences.")

with dist_tab:
    st.subheader("Univariate distribution diagnostics")
    variable = st.selectbox("Phenotype", selected, key="dist_phenotype")
    raw = pd.to_numeric(analysis_df[variable], errors="coerce").replace([np.inf, -np.inf], np.nan)
    x = raw.dropna().astype(float)
    if x.empty:
        st.warning("No finite numeric observations for this variable.")
    else:
        diagnostics = distribution_tests(x)
        shape = distribution_diagnostics(analysis_df, variable)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Valid observations", f"{len(x):,}")
        c2.metric("Skewness", f"{shape['skewness']:.3f}" if np.isfinite(shape['skewness']) else "—")
        c3.metric("Excess kurtosis", f"{shape['kurtosis_excess']:.3f}" if np.isfinite(shape['kurtosis_excess']) else "—")
        c4.metric("Shapiro–Wilk p", f"{diagnostics['shapiro_p']:.3g}" if np.isfinite(diagnostics['shapiro_p']) else "—")
        chart1, chart2 = st.columns(2)
        with chart1:
            fig = px.histogram(x=x, nbins=40, histnorm="probability density", marginal="box",
                               title=f"Histogram and box summary: {variable}", opacity=.78)
            if len(x) >= 3 and x.nunique() > 1:
                grid = np.linspace(float(x.min()), float(x.max()), 250)
                try:
                    kde = stats.gaussian_kde(x.to_numpy())
                    fig.add_trace(go.Scatter(x=grid, y=kde(grid), mode="lines", name="Kernel density"))
                except Exception:
                    pass
            st.plotly_chart(style_plotly(fig, 390), use_container_width=True)
        with chart2:
            if len(x) >= 3 and x.nunique() > 1:
                theoretical, ordered = stats.probplot(x.to_numpy(), dist="norm", fit=False)
                figq = go.Figure()
                figq.add_trace(go.Scatter(x=theoretical, y=ordered, mode="markers", name="Observed quantiles"))
                slope, intercept, _ = stats.probplot(x.to_numpy(), dist="norm", fit=True)[1]
                xx = np.asarray(theoretical)
                figq.add_trace(go.Scatter(x=xx, y=intercept + slope * xx, mode="lines", name="Reference line"))
                figq.update_layout(title="Normal Q–Q plot", xaxis_title="Theoretical normal quantiles", yaxis_title="Observed quantiles")
                st.plotly_chart(style_plotly(figq, 390), use_container_width=True)
            else:
                st.info("At least three non-constant observations are needed for a Q–Q plot.")
        ecdf = np.sort(x.to_numpy())
        fig_ecdf = go.Figure(go.Scatter(x=ecdf, y=np.arange(1, len(ecdf) + 1) / len(ecdf),
                                        mode="lines", name="Empirical CDF"))
        fig_ecdf.update_layout(title="Empirical cumulative distribution", xaxis_title=variable, yaxis_title="Cumulative proportion")
        st.plotly_chart(style_plotly(fig_ecdf, 300), use_container_width=True)
        with st.expander("Normality test details and interpretation"):
            st.json(diagnostics)
            st.warning(diagnostics["normality_note"] + " Normality tests assess distributional shape; they do not establish whether a phenotype is biologically valid or whether a mixed model is appropriate.")
        st.markdown("**Potential extreme observations**")
        flags = pd.DataFrame({"value": x.to_numpy(), "source_index": x.index.to_numpy()})
        q1, q3 = x.quantile(.25), x.quantile(.75); iqr = q3 - q1
        med = x.median(); mad = stats.median_abs_deviation(x.to_numpy(), scale="normal")
        flags["IQR_flag"] = (flags.value < q1 - 1.5 * iqr) | (flags.value > q3 + 1.5 * iqr) if iqr > 0 else False
        flags["MAD_flag"] = np.abs(flags.value - med) > 3.5 * mad if mad > 0 else False
        flagged = flags[flags.IQR_flag | flags.MAD_flag].sort_values("value")
        st.caption(f"{len(flagged):,} observations flagged by at least one rule. Review instrument, duration, protocol and animal context before deciding whether any value is erroneous.")
        st.dataframe(flagged.head(500), use_container_width=True, hide_index=True)
        st.download_button("Download flagged observations", flagged.to_csv(index=False),
                           f"{variable}_distribution_flags.csv", mime="text/csv")

with group_tab:
    st.subheader("Stratified phenotype distributions")
    # Animal identifiers are keys, not meaningful grouping factors.
    cat_cols = [
        c for c in analysis_df.columns
        if c != animal_col and c not in selected
        and analysis_df[c].nunique(dropna=True) <= 30
    ]
    if not cat_cols:
        st.info("No suitable low-cardinality grouping variables were detected.")
    else:
        g1, g2 = st.columns(2)
        group_col = g1.selectbox("Primary grouping variable", cat_cols, key="desc_group")
        outcome = g2.selectbox("Outcome phenotype", selected, key="desc_group_outcome")
        secondary_options = ["None"] + [c for c in cat_cols if c != group_col]
        secondary_col = st.selectbox(
            "Secondary grouping variable (bar colour)", secondary_options,
            key="desc_group_secondary",
            help="Choose a second factor such as measurement round, breed, diet or assessor to create clustered bars."
        )
        statistic = st.radio(
            "Bar summary", ["Mean", "Median"], horizontal=True, key="desc_group_stat",
            help="Mean bars show 95% t confidence intervals; median bars show the interquartile range."
        )

        grouped = grouped_distribution(analysis_df, group_col, outcome)
        st.markdown("**Primary-group summary**")
        st.dataframe(grouped, use_container_width=True, hide_index=True)
        st.download_button("Download stratified summary", grouped.to_csv(index=False),
                           "stratified_distribution_summary.csv", mime="text/csv")

        st.markdown("**Grouped comparison**")
        bar_columns = [group_col, outcome]
        if secondary_col != "None":
            bar_columns.append(secondary_col)
        if animal_col and animal_col in analysis_df.columns:
            bar_columns.append(animal_col)
        bar_data = analysis_df[bar_columns].copy()
        bar_data[outcome] = pd.to_numeric(bar_data[outcome], errors="coerce")
        bar_data = bar_data.replace([np.inf, -np.inf], np.nan).dropna(subset=[group_col, outcome])
        if secondary_col != "None":
            bar_data = bar_data.dropna(subset=[secondary_col])

        # In record-level mode, first average repeated records within each animal
        # and displayed stratum. This prevents animals with more records from
        # receiving disproportionate weight in the group summaries.
        strata_cols = [group_col] + ([secondary_col] if secondary_col != "None" else [])
        if not unit.startswith("Animal-level") and animal_col and animal_col in bar_data.columns:
            bar_data = (
                bar_data.groupby(strata_cols + [animal_col], observed=True, dropna=False)[outcome]
                .mean().reset_index()
            )

        if bar_data.empty:
            st.info("No valid observations are available for the selected grouping variables and phenotype.")
        else:
            summary = (
                bar_data.groupby(strata_cols, observed=True, dropna=False)[outcome]
                .agg(n="count", mean="mean", median="median", sd="std",
                     q1=lambda x: x.quantile(0.25), q3=lambda x: x.quantile(0.75))
                .reset_index()
            )
            if statistic == "Mean":
                summary["bar_value"] = summary["mean"]
                summary["error_plus"] = summary.apply(
                    lambda r: stats.t.ppf(0.975, r["n"] - 1) * r["sd"] / np.sqrt(r["n"])
                    if r["n"] > 1 and pd.notna(r["sd"]) else np.nan, axis=1
                )
                summary["error_minus"] = summary["error_plus"]
                error_label = "95% CI"
            else:
                summary["bar_value"] = summary["median"]
                summary["error_plus"] = summary["q3"] - summary["median"]
                summary["error_minus"] = summary["median"] - summary["q1"]
                error_label = "IQR"

            if summary[group_col].nunique(dropna=True) > 15:
                st.warning("The primary grouping variable has more than 15 levels; consider a lower-cardinality factor for a readable chart.")
            if secondary_col != "None" and summary[secondary_col].nunique(dropna=True) > 12:
                st.warning("The secondary grouping variable has more than 12 levels; consider a simpler grouping factor.")

            fig_bar = px.bar(
                summary, x=group_col, y="bar_value",
                color=secondary_col if secondary_col != "None" else None,
                barmode="group", text="bar_value",
                error_y="error_plus", error_y_minus="error_minus",
                title=f"{statistic} {outcome} by {group_col}"
                + (f" and {secondary_col}" if secondary_col != "None" else ""),
                labels={"bar_value": f"{statistic} {outcome}", group_col: group_col}
            )
            fig_bar.update_traces(texttemplate="%{y:.2f}", textposition="outside", cliponaxis=False)
            fig_bar.update_layout(legend_title_text=secondary_col if secondary_col != "None" else None)
            fig_bar.update_layout(margin=dict(t=70, b=70))
            st.plotly_chart(style_plotly(fig_bar, 450), use_container_width=True)

            display_summary = summary.copy()
            display_summary["error_type"] = error_label
            st.dataframe(display_summary, use_container_width=True, hide_index=True)
            st.download_button(
                "Download grouped-bar data (CSV)", display_summary.to_csv(index=False),
                "grouped_bar_summary.csv", mime="text/csv"
            )

        st.markdown("**Distribution profile**")
        plot_data = analysis_df[[group_col, outcome]].copy()
        plot_data[outcome] = pd.to_numeric(plot_data[outcome], errors="coerce")
        plot_data = plot_data.replace([np.inf, -np.inf], np.nan).dropna()
        if not plot_data.empty:
            figg = px.violin(plot_data, x=group_col, y=outcome, box=True, points="outliers",
                             title=f"{outcome} distribution by {group_col}", color=group_col)
            st.plotly_chart(style_plotly(figg, 420), use_container_width=True)
        st.caption(
            "The grouped bars complement the violin plot: bars compare group means or medians, "
            "while violins show the underlying distribution. For record-level data, repeated "
            "measurements are averaged within animal and stratum before bar summaries are calculated. "
            "Mean bars use 95% t confidence intervals across animals; median bars show the IQR. "
            "These are descriptive summaries, not adjusted mixed-model comparisons."
        )

with corr_tab:
    st.subheader("Exploratory phenotype association")
    method = st.radio("Correlation estimator", ["spearman", "pearson", "kendall"], horizontal=True,
                      help="Spearman is rank-based and less sensitive to extreme values; Pearson describes linear association; Kendall is rank concordance.")
    corr, pair_n = correlation_matrix(analysis_df, selected, method=method)
    figc = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r",
                     title=f"{method.title()} correlation matrix")
    st.plotly_chart(style_plotly(figc, max(360, min(700, 45 * len(selected) + 180))), use_container_width=True)
    with st.expander("Pairwise valid sample sizes"):
        st.dataframe(pair_n, use_container_width=True)
    st.download_button("Download correlation matrix", corr.to_csv(), "phenotype_correlations.csv", mime="text/csv")
    st.caption("Pairwise-complete observations are used. Correlation is not causation; repeated records may inflate apparent precision if animal clustering is ignored.")

with categorical_tab:
    st.subheader("Categorical composition")
    categorical = [c for c in analysis_df.columns if not pd.api.types.is_numeric_dtype(analysis_df[c]) and analysis_df[c].nunique(dropna=True) <= 100]
    if not categorical:
        st.info("No categorical variables with 100 or fewer observed levels were detected.")
    else:
        cat = st.selectbox("Categorical variable", categorical, key="desc_categorical")
        freq = categorical_frequency(analysis_df, cat)
        st.dataframe(freq, use_container_width=True, hide_index=True)
        figf = px.bar(freq.head(40), x="category", y="n", title=f"Frequency distribution: {cat}", text="n")
        st.plotly_chart(style_plotly(figf, 380), use_container_width=True)
        st.download_button("Download category frequencies", freq.to_csv(index=False),
                           f"{cat}_frequencies.csv", mime="text/csv")

# Methane-specific extensions are grouped in one dedicated workspace.
with methane_research_tab:
    methane_tab, duration_tab, variability_tab, protocol_tab, interpretation_tab = st.tabs([
        "Phenotype domains", "Duration sensitivity", "Within/between-animal",
        "Batch & protocol", "Scientific interpretation"
    ])
    methane_df = derive_duration_normalised_phenotypes(df)
    catalog = phenotype_catalog(methane_df)
    with methane_tab:
        st.subheader("Methane phenotype domains")
        if catalog.empty:
            st.info("No recognised methane-specific variables were found. Review variable mapping or use the custom phenotype builder.")
        else:
            st.dataframe(catalog, use_container_width=True, hide_index=True)
            domain = st.selectbox("Phenotype domain", catalog["phenotype_domain"].drop_duplicates().tolist(), key="methane_domain")
            domain_vars = catalog.loc[catalog.phenotype_domain == domain, "variable"].tolist()
            st.write("Available variables: " + ", ".join(domain_vars))
            chosen = st.selectbox("Profile variable", domain_vars, key="methane_profile_variable")
            vals = pd.to_numeric(methane_df[chosen], errors="coerce").replace([np.inf,-np.inf],np.nan).dropna()
            if not vals.empty:
                st.metric("Valid records", f"{len(vals):,}")
                st.dataframe(descriptive_statistics(methane_df, [chosen]), use_container_width=True, hide_index=True)
                figp = px.histogram(x=vals, nbins=35, marginal="box", title=f"{domain}: {chosen}")
                st.plotly_chart(style_plotly(figp, 350), use_container_width=True)
        st.caption("The domain labels organise available variables; they do not validate units, calibration or the physical interpretation of derived rates.")

    with duration_tab:
        st.subheader("Recording-duration sensitivity")
        duration_candidates = [c for c in ["full_duration_sec", "recording_duration", "peak_duration_sec"] if c in methane_df.columns]
        if not duration_candidates:
            st.info("No recording-duration field is available in this dataset.")
        else:
            dcol = st.selectbox("Duration variable", duration_candidates, key="methane_duration_col")
            outcome_candidates = catalog.variable.tolist() if not catalog.empty else selected
            outcome = st.selectbox("Outcome", outcome_candidates, key="methane_duration_outcome")
            try:
                sens, duration_summary = duration_sensitivity_profile(methane_df, outcome, dcol, animal_col)
                st.dataframe(sens, use_container_width=True, hide_index=True)
                st.download_button("Download duration sensitivity", sens.to_csv(index=False), "methane_duration_sensitivity.csv", mime="text/csv")
                st.json(duration_summary)
                if len(sens):
                    figd = px.line(sens, x="minimum_duration_seconds", y="mean", markers=True,
                                   title=f"Mean {outcome} across minimum-duration thresholds")
                    st.plotly_chart(style_plotly(figd, 350), use_container_width=True)
                st.caption(duration_summary["note"])
            except (ValueError, KeyError) as exc:
                st.warning(str(exc))

    with variability_tab:
        st.subheader("Within- and between-animal variability")
        if not animal_col:
            st.info("An animal identifier is required for this analysis.")
        else:
            outcome = st.selectbox("Phenotype", catalog.variable.tolist() if not catalog.empty else selected, key="methane_variability_outcome")
            try:
                animal_profile, variability = within_between_variability(methane_df, animal_col, outcome)
                m1,m2,m3 = st.columns(3)
                m1.metric("Animals", f"{variability['n_animals']:,}")
                m2.metric("Animals with repeats", f"{variability['animals_with_repeats']:,}")
                m3.metric("Records", f"{variability['n_records']:,}")
                st.json(variability)
                st.dataframe(animal_profile, use_container_width=True, hide_index=True)
                st.download_button("Download animal variability profile", animal_profile.to_csv(index=False),
                                   "within_between_animal_variability.csv", mime="text/csv")
                st.caption(variability["note"])
            except (ValueError, KeyError) as exc:
                st.warning(str(exc))

    with protocol_tab:
        st.subheader("Batch, assessor and protocol stratification")
        protocol_candidates = [c for c in ["Assessor", "Round", "feedtime", "Diurnality", "Description", "Member", "Dataset", "file_date", "log_day"] if c in methane_df.columns and methane_df[c].nunique(dropna=True) > 1]
        if not protocol_candidates:
            st.info("No protocol or batch variables with multiple observed levels were detected.")
        else:
            outcome = st.selectbox("Outcome phenotype", catalog.variable.tolist() if not catalog.empty else selected, key="methane_protocol_outcome")
            factor = st.selectbox("Protocol / batch factor", protocol_candidates, key="methane_protocol_factor")
            ptab = protocol_strata(methane_df, outcome, factor, animal_col)
            st.dataframe(ptab, use_container_width=True, hide_index=True)
            st.download_button("Download protocol-stratified profile", ptab.to_csv(index=False),
                               "methane_protocol_strata.csv", mime="text/csv")
            if not ptab.empty:
                figb = px.box(methane_df, x=factor, y=outcome, points="outliers", title=f"{outcome} by {factor}")
                st.plotly_chart(style_plotly(figb, 380), use_container_width=True)
            st.caption("These are unadjusted strata. Protocol factors may be confounded with animal, site, diet, date or measurement order; use an appropriate mixed model for adjusted inference.")

    with interpretation_tab:
        st.subheader("Automated, rule-based scientific interpretation")
        outcome = st.selectbox("Outcome phenotype", catalog.variable.tolist() if not catalog.empty else selected, key="methane_interpret_outcome")
        notes = scientific_interpretation(outcome)
        duration_candidates = [c for c in ["full_duration_sec", "recording_duration", "peak_duration_sec"] if c in methane_df.columns]
        if duration_candidates:
            try:
                _, ds = duration_sensitivity_profile(methane_df, outcome, duration_candidates[0], animal_col)
                notes = scientific_interpretation(outcome, duration_summary=ds)
            except (ValueError, KeyError):
                pass
        if animal_col:
            try:
                _, vs = within_between_variability(methane_df, animal_col, outcome)
                notes = scientific_interpretation(outcome, duration_summary=ds if duration_candidates and 'ds' in locals() else None, variability_summary=vs)
            except (ValueError, KeyError):
                pass
        protocol_candidates = [c for c in ["Assessor", "Round", "feedtime", "Diurnality", "Member"] if c in methane_df.columns and methane_df[c].nunique(dropna=True)>1]
        if protocol_candidates:
            try:
                pt = protocol_strata(methane_df, outcome, protocol_candidates[0], animal_col)
                notes = scientific_interpretation(outcome, duration_summary=ds if duration_candidates and 'ds' in locals() else None,
                                                  variability_summary=vs if animal_col and 'vs' in locals() else None, protocol_table=pt)
            except (ValueError, KeyError):
                pass
        for i, note in enumerate(notes, 1):
            st.markdown(f"**{i}.** {note}")
        st.caption("Interpretations are generated from explicit statistical rules and observed summaries, not a generative AI model. Review against the study protocol and biological context before publication.")
        st.download_button("Download interpretation notes", "\n".join(f"{i+1}. {x}" for i,x in enumerate(notes)),
                           "methane_scientific_interpretation.txt", mime="text/plain")
