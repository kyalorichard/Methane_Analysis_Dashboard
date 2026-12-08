import streamlit as st
st.set_page_config(page_title="Guided workflows | Methane Phenotype Analytics",page_icon="🧭",layout="wide")
from analysis_engine.ui import header, metric_row, empty_state, render_sidebar_navigation
from analysis_engine.research_intelligence import dataset_readiness, automated_recommendations
from platform_core.auth import require_principal

require_principal()
render_sidebar_navigation()
header("Guided research workflow","Follow these steps in order. Each step tells you what to do, why it matters and where to go next.",badge="START HERE")

df=st.session_state.get("data")
roles=st.session_state.get("roles",{})
definitions=st.session_state.get("phenotype_definitions",{})
has_data=df is not None
readiness=dataset_readiness(df,roles,st.session_state.get("measurement_protocol",{})) if has_data else None
animal=roles.get("animal_id")
has_animal=bool(animal and has_data and animal in df.columns)
metric_row([
    ("DATASET",st.session_state.get("data_name","None") if has_data else "None","Active research dataset"),
    ("RECORDS",f"{len(df):,}" if has_data else "0","Source observations"),
    ("ANIMALS",f"{df[animal].nunique():,}" if has_animal else "Not mapped","Unique animals"),
    ("DATA READINESS",f"{readiness['readiness_pct']:.0f}%" if readiness else "—","Metadata and structure checklist")
])

steps=[
    ("01","Create or open a project","Give the study a name and keep its datasets, settings and analysis results together. You can resume the project later.","pages/00_Project_Workspace.py","Open project workspace",bool(st.session_state.get("active_project_id"))),
    ("02","Import and describe your measurements","Upload CSV, Excel or Parquet data. Confirm species, instrument, units, calibration, recording duration and measurement protocol.","pages/16_Species_Protocol_Configuration.py","Set up the study",bool(st.session_state.get("measurement_protocol"))),
    ("03","Check and prepare the data","Review missing values, duplicates, impossible values and animal IDs. Inspect flags before applying any changes; the original data should remain recoverable.","pages/01_Data_Quality_QC_Centre.py","Check data quality",bool(st.session_state.get("central_qc_report"))),
    ("04","Explore and validate methane phenotypes","Review distributions, duration sensitivity, repeated-measure structure and group differences. Confirm what each methane variable and unit actually represents.","pages/02_Descriptive_Analysis.py","Explore the measurements",bool(st.session_state.get("descriptive_analysis_completed"))),
    ("05","Estimate statistical effects and animal BLUPs","Fit a suitable model for repeated animal records. If needed, extract animal-specific phenotypic BLUPs after adjusting for fixed effects. These are not genetic breeding values.","pages/03_Statistical_Models.py","Run statistical models / BLUPs",bool(st.session_state.get("animal_blup_result") or st.session_state.get("canonical_statistical_model_summary"))),
    ("06","Test predictive models","Use the Unified Research Model Lab. Keep all records from an animal in one validation fold. If you have BLUPs, the optional BLUP → ML workflow predicts phenotypic BLUP proxies only.","pages/34_Advanced_ML_Explainability.py","Run animal-grouped ML",bool(st.session_state.get("ml_benchmark_results") or st.session_state.get("blup_ml_result"))),
    ("07","Check consistency over time","Review repeated rounds, animal trajectories, emitter persistence and sensitivity to analysis choices.","pages/20_Longitudinal_Emitter_Tracking.py","Review longitudinal patterns",bool(st.session_state.get("longitudinal_emitter_analysis_completed"))),
    ("08","Create and save research outputs","Generate tables, figures, methods descriptions, result files and a reproducibility record for sharing or manuscript preparation.","pages/27_Scientific_Publication_Suite.py","Prepare research outputs",bool(st.session_state.get("publication_bundle"))),
]
completed=sum(bool(x[5]) for x in steps)
with st.expander("How to use this dashboard if you are not a statistician", expanded=not has_data):
    st.markdown("""1. Start with **Projects & datasets** and import your data.
2. Follow the numbered steps from top to bottom.
3. Use the recommended/default settings unless your study protocol requires a change.
4. Read the short explanation beside each analysis before running it.
5. Download results only after checking the warnings and scientific limitations.

You do not need to open every analysis page. The main workflow covers the standard research journey; additional methods are organised under the relevant research section in the sidebar.""")
    if not has_data:
        st.page_link("pages/00_Project_Workspace.py", label="Start by creating or opening a project", icon="🗂️", use_container_width=True)

st.subheader("Research pathway")
st.progress(completed/len(steps))
st.caption(f"{completed} of {len(steps)} workflow indicators currently satisfied. Completion is indicative and does not certify scientific validity.")
cols=st.columns(2)
for i,(num,title,desc,target,action,done) in enumerate(steps):
    with cols[i%2]:
        with st.container(border=True):
            st.markdown(f"**STEP {num} · {'INDICATOR MET' if done else 'PENDING'}**")
            st.subheader(title)
            st.write(desc)
            st.page_link(target,label=action,icon="✅" if done else "➡️",use_container_width=True)

st.divider()
left,right=st.columns([1.1,.9])
with left:
    st.subheader("Recommended next analyses")
    if has_data:
        for rec in automated_recommendations(df,roles)[:6]:
            st.markdown(f"**{rec['priority']} — {rec['analysis']}**")
            st.caption(rec["reason"])
    else:
        st.info("Import a dataset to receive study-specific recommendations.")
with right:
    st.subheader("Scientific guardrails")
    st.info("Keep repeated observations from the same animal together in model validation. Record-level random splits can create leakage and optimistic performance estimates.")
    st.warning("Sensor concentration, AUC and other instrument signals are not methane mass flux (e.g. g/day) without a validated calibration model.")
    st.caption("Treat clusters as exploratory until stability and external biological validity have been demonstrated.")
if not has_data:
    empty_state("No active dataset yet","Import a CSV, Parquet or Excel dataset from the sidebar to begin the research pathway.")
