import streamlit as st
import pandas as pd
from analysis_engine.ui import header, get_data, numeric_cols, get_roles, choose_col, render_sidebar_navigation
from analysis_engine.statistics import fit_ols, fit_gee, fit_mixedlm
from analysis_engine.settings_config import load_active_settings
from analysis_engine.service_registry import get_service
from analysis_engine.result_contracts import build_analysis_result, coefficient_table
from analysis_engine.data_provenance import dataframe_fingerprint

st.set_page_config(page_title="Statistical models & animal BLUPs", page_icon="📐", layout="wide")
render_sidebar_navigation()
_cfg = load_active_settings(st.session_state)
_stats_cfg = _cfg.get("statistics", {})
header("Statistical models & animal BLUPs", "One place for conventional inference, mixed-effects modelling and animal-level phenotypic BLUP extraction.")
df = get_data(); nums = numeric_cols(df); roles = get_roles(df)
if df is None or df.empty:
    st.info("Start by importing a dataset or opening a saved research project.")
    st.stop()

outcome = choose_col(df, "Methane outcome", roles.get("methane"), nums)
animal = choose_col(df, "Animal identifier (required for repeated-measure models and BLUPs)", roles.get("animal_id"))
predictor_options = [c for c in df.columns if c not in {outcome, animal}]
default_predictors = [c for c in [roles.get("breed"), roles.get("sex"), roles.get("round"), roles.get("weight")] if c in predictor_options]
predictors = st.multiselect("Adjustment variables / fixed effects", predictor_options, default=default_predictors,
    help="Choose variables that should be adjusted for when estimating animal-specific deviations.")

model_tab, blup_tab = st.tabs(["1 · Conventional statistical models", "2 · Animal BLUP extraction"])
with model_tab:
    st.caption("Use OLS only when independent observations are defensible. GEE estimates population-average effects; mixed-effects models estimate conditional effects and account for animal-level clustering.")
    method = st.radio("Model", ["OLS with HC3 robust standard errors", "GEE exchangeable correlation", "Linear mixed-effects random intercept"], horizontal=True)
    alpha = st.number_input("Significance threshold (α)", min_value=0.001, max_value=0.20, value=float(_stats_cfg.get("alpha", 0.05)), step=0.005, format="%.3f")
    if st.button("Fit statistical model", type="primary", key="fit_conventional_model"):
        try:
            if method.startswith("OLS"):
                fit = fit_ols(df, outcome, predictors)
            elif method.startswith("GEE"):
                if not animal: raise ValueError("Map an animal identifier before fitting GEE.")
                fit = fit_gee(df, outcome, predictors, animal)
            else:
                if not animal: raise ValueError("Map an animal identifier before fitting a mixed-effects model.")
                fit = fit_mixedlm(df, outcome, predictors, animal)
            st.session_state["canonical_statistical_model_summary"] = fit.summary().as_text()
            effects = coefficient_table(fit, alpha=float(alpha))
            st.session_state["canonical_statistical_effects"] = effects
            method_key = "OLS-HC3" if method.startswith("OLS") else ("GEE" if method.startswith("GEE") else "Gaussian mixed-effects random intercept")
            if method.startswith("OLS"):
                estimand = "Conditional mean association under an OLS specification with HC3 robust standard errors"
                caveats = ["HC3 standard errors do not correct dependence among repeated records.", "Use only when the independence structure is defensible."]
            elif method.startswith("GEE"):
                estimand = "Population-average association accounting for within-animal working correlation"
                caveats = ["GEE estimates population-average effects; inference depends on adequate independent clusters and working-correlation assumptions."]
            else:
                estimand = "Subject-specific conditional association with an animal random intercept"
                caveats = ["Random-effect estimates are phenotypic conditional effects, not genetic breeding values.", "Check convergence and variance-component diagnostics."]
            model_contract = build_analysis_result(
                analysis_type="conventional_statistical_model", method=method_key, estimand=estimand,
                status="warning" if getattr(fit, "converged", True) is False else "completed",
                dataset_fingerprint=dataframe_fingerprint(df), n_records=len(df),
                n_animals=int(df[animal].nunique()) if animal and animal in df else None,
                validation={"animal_cluster": animal if method.startswith(("GEE", "Linear mixed")) else None,
                            "alpha": float(alpha)},
                diagnostics=getattr(fit, "_canonical_mixed_diagnostics", {}),
                tables={"coefficients": effects}, caveats=caveats,
                parameters={"outcome": outcome, "predictors": predictors, "model": method})
            st.session_state["canonical_statistical_result_contract"] = model_contract
            st.success("Model fitted. Review convergence and assumptions before interpretation.")
        except Exception as exc:
            st.error(f"Model fitting failed: {type(exc).__name__}: {exc}")
    if st.session_state.get("canonical_statistical_model_summary"):
        model_contract = st.session_state.get("canonical_statistical_result_contract")
        if model_contract:
            st.caption(f"Standard result · {model_contract['method']} · {model_contract['status']} · {model_contract['provenance'].get('n_animals') or 'Animal count unavailable'} animals")
        st.text(st.session_state["canonical_statistical_model_summary"])
        st.download_button("Download model summary", st.session_state["canonical_statistical_model_summary"], "statistical_model_summary.txt")
        effects = st.session_state.get("canonical_statistical_effects")
        if effects is not None:
            st.dataframe(effects, use_container_width=True, hide_index=True)
            st.download_button("Download coefficient table", effects.to_csv(index=False).encode(), "statistical_model_coefficients.csv", "text/csv")

with blup_tab:
    st.markdown("### Estimate animal-specific phenotypic deviations")
    st.write("The model estimates each animal's conditional random-intercept deviation after adjustment for the selected fixed effects. Animals with fewer or noisier records are generally more strongly shrunk toward the population mean.")
    st.warning("These are **phenotypic BLUPs**, not genetic estimated breeding values. No pedigree or genomic relationship matrix is used. Do not interpret them as heritable merit or use them for genetic selection.")
    if not animal:
        st.info("Map a stable animal ID in Data import & variable mapping to enable BLUP extraction.")
    else:
        session_options = ["— None —"] + [c for c in df.columns if c not in {outcome, animal} and c not in predictors]
        session_col = st.selectbox("Optional measurement session / round", session_options, index=0,
            help="Include this only when it represents a protocol/session adjustment appropriate to the study design.")
        reml = st.checkbox("Use REML estimation", value=True, help="REML is generally appropriate for variance-component estimation; use ML when comparing models with different fixed-effect structures.")
        if st.button("Estimate animal BLUPs", type="primary", key="run_animal_blups"):
            try:
                result = get_service("animal_blups")(
                    df, outcome, animal, fixed_effects=predictors,
                    session_col=None if session_col.startswith("—") else session_col,
                    reml=reml,
                )
                st.session_state["animal_blup_result"] = result
                st.success(f"Estimated phenotypic BLUPs for {result['provenance']['n_animals']:,} animals.")
            except Exception as exc:
                st.error(f"BLUP estimation failed: {type(exc).__name__}: {exc}")
        result = st.session_state.get("animal_blup_result")
        if result:
            table = result["tables"]["animal_blups"]
            st.caption(f"Result status: {result['status']} · Model convergence: {result['validation'].get('converged')} · Dataset fingerprint: {str(result['provenance'].get('dataset_fingerprint_sha256') or '')[:16]}…")
            st.dataframe(table, use_container_width=True, hide_index=True)
            st.subheader("Fixed-effect model terms")
            st.dataframe(result["tables"]["fixed_effects"], use_container_width=True, hide_index=True)
            st.download_button("Download animal BLUP table", table.to_csv(index=False).encode(), "animal_phenotypic_blups.csv", "text/csv")
            st.download_button("Download BLUP result metadata", pd.Series({k: str(v) for k, v in result.items() if k != "model"}).to_json(indent=2), "animal_blup_result_metadata.json", "application/json")
            with st.expander("How to interpret these estimates"):
                st.markdown("- **Animal random effect BLUP:** estimated animal-specific deviation from the fixed-effect population mean, in the outcome's units.\n- **Conditional SE / variance:** uncertainty conditional on the fitted model.\n- **Conditional reliability:** model-based shrinkage diagnostic; it is not genomic reliability or heritability.\n- **n_records:** number of valid records contributing to that animal's estimate.")
                for note in result["scientific_caveats"]: st.caption(f"• {note}")
            st.info("Next: open the Unified Research Model Lab and use the ‘BLUP → ML’ section to explore whether independently measured animal-level predictors can predict these phenotypic BLUP proxies. Its validation does not establish genetic prediction.")

st.divider()
st.page_link("pages/38_Conventional_vs_ML_Comparison.py", label="Optional specialist: matched conventional-versus-ML comparison", icon="⚖️")
