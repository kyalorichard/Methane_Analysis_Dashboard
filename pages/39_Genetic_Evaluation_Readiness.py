import streamlit as st
import pandas as pd

from analysis_engine.genetics import (
    validate_pedigree, numerator_relationship_matrix, genomic_relationship_matrix,
    solve_blup, build_selection_index,
)
from analysis_engine.ui import render_sidebar_navigation
from platform_core.auth import require_principal

st.set_page_config(
    page_title="Genetic evaluation readiness | Methane Phenotype Analytics",
    page_icon="🧬",
    layout="wide",
)
require_principal()
render_sidebar_navigation()

st.title("Genetic evaluation readiness")
st.caption(
    "Research utilities for pedigree/genomic relationship data. These workflows are "
    "conditional on valid source data and supplied model assumptions. Animal-ID random "
    "effects, repeatability estimates and ML predictions are not additive genetic EBVs."
)

st.warning(
    "The BLUP calculation below uses a user-supplied residual/genetic variance ratio. "
    "It does not estimate variance components, heritability or validate a breeding "
    "evaluation. Review pedigree completeness, phenotype definitions and model "
    "assumptions before interpreting results."
)

st.subheader("1. Pedigree validation and conditional pedigree BLUP")
ped_file = st.file_uploader("Upload pedigree CSV", type=["csv"], key="phase14_pedigree")
pheno_file = st.file_uploader("Upload phenotype CSV", type=["csv"], key="phase14_pheno")

if ped_file is not None and pheno_file is not None:
    try:
        pedigree = pd.read_csv(ped_file)
        phenotype = pd.read_csv(pheno_file)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            animal = st.selectbox("Pedigree animal ID", pedigree.columns, index=(list(pedigree.columns).index("animal_id") if "animal_id" in pedigree else 0))
        with c2:
            sire = st.selectbox("Sire ID", pedigree.columns, index=(list(pedigree.columns).index("sire_id") if "sire_id" in pedigree else 0))
        with c3:
            dam = st.selectbox("Dam ID", pedigree.columns, index=(list(pedigree.columns).index("dam_id") if "dam_id" in pedigree else 0))
        with c4:
            outcome = st.selectbox("Phenotype outcome", phenotype.columns, index=(list(phenotype.columns).index("phenotype") if "phenotype" in phenotype else 0))
        pheno_animal = st.selectbox(
            "Phenotype animal ID column", phenotype.columns,
            index=(list(phenotype.columns).index(animal) if animal in phenotype.columns else 0),
            key="phase14_pheno_animal",
        )
        fixed_candidates = [
            c for c in phenotype.columns
            if c not in {pheno_animal, outcome}
        ]
        fixed_cols = st.multiselect(
            "Optional fixed-effect covariates",
            fixed_candidates,
            help="Select numeric covariates only. Categorical effects need an explicit, validated coding strategy.",
            key="phase14_fixed_effects",
        )
        ratio = st.number_input(
            "Residual/genetic variance ratio (sigma_e² / sigma_a²)",
            min_value=0.0001, value=1.0, step=0.1, format="%.4f",
        )
        audit = validate_pedigree(pedigree, animal, sire, dam)
        st.write({
            "Animals in pedigree": audit["n_animals"],
            "Founders": audit["n_founders"],
            "Animals with sire": audit["n_with_sire"],
            "Animals with dam": audit["n_with_dam"],
            "Complete parentage": audit["complete_parentage"],
        })
        if st.button("Build A matrix and estimate conditional BLUPs", type="primary", key="phase14_run_blup"):
            try:
                A = numerator_relationship_matrix(pedigree, animal, sire, dam)
                pheno_for_fit = phenotype.rename(columns={pheno_animal: animal})
                fx = pheno_for_fit[fixed_cols].apply(pd.to_numeric, errors="coerce") if fixed_cols else None
                fit = solve_blup(
                    pheno_for_fit, A, fixed_effects=fx, animal_col=animal,
                    outcome_col=outcome, variance_ratio=ratio,
                )
                st.session_state["phase14_blup"] = fit
                st.session_state["phase14_A"] = A
            except Exception as exc:
                st.error(f"Conditional BLUP failed: {type(exc).__name__}: {exc}")
    except Exception as exc:
        st.error(f"Pedigree/phenotype validation failed: {type(exc).__name__}: {exc}")

if "phase14_blup" in st.session_state:
    fit = st.session_state["phase14_blup"]
    st.markdown("**Conditional animal effects**")
    st.dataframe(fit["animal_effects"], use_container_width=True, hide_index=True)
    st.caption(
        f"{fit['method']} · {fit['n_records']:,} phenotype records · "
        f"{fit['n_animals_in_relationship']:,} animals in relationship matrix · "
        f"variance ratio {fit['variance_ratio']:.4g}"
    )
    st.info(fit["caution"])
    st.download_button(
        "Download conditional animal BLUPs",
        fit["animal_effects"].to_csv(index=False).encode("utf-8"),
        "conditional_animal_blups.csv", "text/csv", key="phase14_download_blups",
    )
    st.download_button(
        "Download pedigree relationship matrix (A)",
        st.session_state["phase14_A"].to_csv().encode("utf-8"),
        "pedigree_relationship_matrix_A.csv", "text/csv", key="phase14_download_A",
    )

st.divider()
st.subheader("2. Genomic relationship matrix (G)")
geno_file = st.file_uploader(
    "Upload genotype dosage CSV (animal ID plus SNP columns coded 0/1/2)",
    type=["csv"], key="phase14_genotypes",
)
if geno_file is not None:
    try:
        genotype = pd.read_csv(geno_file)
        animal_col = st.selectbox(
            "Genotype animal ID column", genotype.columns,
            index=(list(genotype.columns).index("animal_id") if "animal_id" in genotype.columns else 0),
            key="phase14_genomic_animal",
        )
        min_maf = st.slider("Minimum minor allele frequency", 0.0, 0.20, 0.01, 0.01)
        if st.button("Calculate genomic relationship matrix", key="phase14_run_G"):
            G = genomic_relationship_matrix(genotype, animal_col, min_maf=min_maf)
            st.session_state["phase14_G"] = G
    except Exception as exc:
        st.error(f"Genomic relationship calculation failed: {type(exc).__name__}: {exc}")

if "phase14_G" in st.session_state:
    G = st.session_state["phase14_G"]
    st.caption(f"{G.shape[0]:,} animals × {G.shape[1]:,} animals")
    st.dataframe(G, use_container_width=True)
    st.download_button(
        "Download genomic relationship matrix (G)",
        G.to_csv().encode("utf-8"), "genomic_relationship_matrix_G.csv",
        "text/csv", key="phase14_download_G",
    )

st.divider()
st.subheader("3. Selection index from validated EBVs")
st.caption(
    "This workflow accepts EBV columns only. Do not enter raw phenotypes, random "
    "intercepts or ordinary ML predictions as EBVs."
)
ebv_file = st.file_uploader("Upload a table of validated EBVs (CSV)", type=["csv"], key="phase14_ebv_file")
if ebv_file is not None:
    try:
        ebvs = pd.read_csv(ebv_file)
        id_col = st.selectbox(
            "EBV animal ID column", ebvs.columns,
            index=(list(ebvs.columns).index("animal_id") if "animal_id" in ebvs.columns else 0),
            key="phase14_ebv_id",
        )
        trait_cols = [c for c in ebvs.select_dtypes(include="number").columns if c != id_col]
        selected_traits = st.multiselect("EBV traits to include", trait_cols, key="phase14_index_traits")
        weights = {}
        if selected_traits:
            st.markdown("Enter explicit economic or breeding-objective weights:")
            for i, trait in enumerate(selected_traits):
                weights[trait] = st.number_input(
                    f"Weight · {trait}", value=1.0, step=0.1,
                    key=f"phase14_weight_{i}_{trait}",
                )
        if st.button("Calculate weighted selection index", disabled=not selected_traits, key="phase14_run_index"):
            try:
                prepared = ebvs.rename(columns={id_col: "animal_id"})
                index = build_selection_index(prepared, weights)
                st.session_state["phase14_selection_index"] = index
            except Exception as exc:
                st.error(f"Selection index failed: {type(exc).__name__}: {exc}")
    except Exception as exc:
        st.error(f"Could not read EBV file: {type(exc).__name__}: {exc}")

if "phase14_selection_index" in st.session_state:
    index = st.session_state["phase14_selection_index"]
    st.dataframe(index, use_container_width=True, hide_index=True)
    st.download_button(
        "Download weighted selection index",
        index.to_csv(index=False).encode("utf-8"),
        "weighted_selection_index.csv", "text/csv", key="phase14_download_index",
    )
    st.warning(
        "The index is only as defensible as the supplied EBVs, trait definitions, "
        "genetic evaluation and weights. Confirm that trait directions, units and "
        "economic weights are compatible before selection decisions."
    )

st.divider()
st.subheader("4. Scientific interpretation and data requirements")
st.markdown(
    "- Repeated animal records support repeatability and longitudinal modelling; they do not by themselves identify heritability.\n"
    "- Pedigree BLUP requires verified sire/dam links and an appropriate genetic model.\n"
    "- GBLUP requires quality-controlled SNP data, population-structure assessment and a validated genomic relationship matrix.\n"
    "- The current BLUP utility uses a supplied variance ratio; variance components and heritability are not estimated.\n"
    "- Methane production, yield, intensity and concentration are distinct phenotypes and must retain their measurement definitions and units.\n"
    "- Methane prediction and SHAP remain in the existing animal-grouped Model Lab; external validation must use an independent cohort."
)
