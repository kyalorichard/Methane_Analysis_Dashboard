import streamlit as st
import pandas as pd

from analysis_engine.genetics import (
    validate_pedigree, numerator_relationship_matrix, genomic_relationship_matrix,
    solve_blup, build_selection_index,
)
from analysis_engine.ui import render_sidebar_navigation

render_sidebar_navigation()
st.title("Genetic evaluation readiness")
st.caption("Pedigree/genomic BLUP utilities are conditional on valid relationship data and supplied variance ratios. Animal-ID random effects alone are not EBVs.")

st.subheader("Pedigree BLUP")
ped_file = st.file_uploader("Upload pedigree CSV", type=["csv"], key="phase14_pedigree")
pheno_file = st.file_uploader("Upload phenotype CSV", type=["csv"], key="phase14_pheno")
if ped_file and pheno_file:
    try:
        pedigree = pd.read_csv(ped_file)
        phenotype = pd.read_csv(pheno_file)
        animal = st.text_input("Animal ID column", "animal_id")
        sire = st.text_input("Sire ID column", "sire_id")
        dam = st.text_input("Dam ID column", "dam_id")
        outcome = st.text_input("Phenotype column", "phenotype")
        ratio = st.number_input("Residual/genetic variance ratio (sigma_e² / sigma_a²)", min_value=0.0001, value=1.0)
        audit = validate_pedigree(pedigree, animal, sire, dam)
        st.write({k:v for k,v in audit.items() if k!="pedigree"})
        if st.button("Build A matrix and estimate conditional BLUPs"):
            A = numerator_relationship_matrix(pedigree, animal, sire, dam)
            fit = solve_blup(phenotype, A, animal_col=animal, outcome_col=outcome, variance_ratio=ratio)
            st.dataframe(fit["animal_effects"], use_container_width=True)
            st.caption(fit["caution"])
            st.download_button("Download animal BLUPs", fit["animal_effects"].to_csv(index=False), "animal_blups.csv", "text/csv")
    except Exception as exc:
        st.error(str(exc))

st.divider()
st.subheader("Genomic relationship matrix")
geno_file = st.file_uploader("Upload genotype dosage CSV (animal ID + SNP columns coded 0/1/2)", type=["csv"], key="phase14_genotypes")
if geno_file:
    try:
        genotype = pd.read_csv(geno_file)
        animal = st.text_input("Genomic animal ID column", "animal_id", key="genomic_animal")
        if st.button("Calculate genomic relationship matrix"):
            G = genomic_relationship_matrix(genotype, animal)
            st.dataframe(G, use_container_width=True)
            st.download_button("Download genomic relationship matrix", G.to_csv(), "genomic_relationship_matrix.csv", "text/csv")
    except Exception as exc:
        st.error(str(exc))

st.info("Selection indices require validated EBVs for every trait and explicit economic/selection weights. Do not combine ordinary ML predictions with EBVs as if they were the same quantity.")
