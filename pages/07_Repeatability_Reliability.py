import streamlit as st
from analysis_engine.ui import header, render_sidebar_navigation

st.set_page_config(page_title="Repeatability & reliability | Methane Phenotype Analytics", page_icon="📏", layout="wide")
render_sidebar_navigation()
header(
    "Repeatability & reliability — consolidated",
    "This compatibility route now points to the single maintained reliability and agreement workflow.",
)
st.info("To prevent duplicate analyses and inconsistent estimates, ICC, repeatability, within-/between-animal variability and agreement methods are maintained in one canonical workspace.")
st.page_link(
    "pages/33_Reliability_and_Agreement.py",
    label="Open canonical Reliability & Agreement workspace",
    icon="📏",
    use_container_width=True,
)
