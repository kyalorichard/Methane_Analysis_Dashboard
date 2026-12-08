import streamlit as st
import os
import hashlib
import pandas as pd
import numpy as np
from pathlib import Path
from analysis_engine.io import load_uploaded_data, validate_dataset, infer_roles
from analysis_engine.metrics import dataset_profile
from analysis_engine.plots import missingness_plot, correlation_plot, numeric_distribution
from analysis_engine.ui import apply_style, header, metric_row
from platform_core.auth import require_principal, tenant_memberships_for_subject
from platform_core.species import infer_species_roles, PROFILES
from platform_core.data_governance import inspect_dataset, validate_species_dataset
from platform_core.database import configured
from platform_core import storage

st.set_page_config(page_title='Methane Phenotype Analytics',page_icon='🐑',layout='wide',initial_sidebar_state='expanded')
apply_style()
principal = require_principal()
st.session_state['user_id'] = principal.subject
if os.getenv('AUTH_MODE','development').lower() == 'entra_proxy':
    memberships = tenant_memberships_for_subject(principal.subject)
    if len(memberships) > 1:
        tenant_options = {m['tenant_name']: m['tenant_id'] for m in memberships}
        with st.sidebar:
            selected_tenant = st.selectbox('Institutional workspace', list(tenant_options), index=list(tenant_options.values()).index(principal.tenant_id), key='tenant_workspace_selector')
        if tenant_options[selected_tenant] != principal.tenant_id:
            st.session_state['active_tenant_id'] = tenant_options[selected_tenant]
            st.rerun()

DATA_PATH=Path(__file__).parent/'data'/'ICARDA_sheep_methane_phenotypes.csv'

def progress_step(label, completed, description=""):
    """Display an analysis-readiness step in the sidebar."""
    icon = "✓" if completed else "○"
    status = "Complete" if completed else "Pending"

    with st.container():
        col1, col2 = st.columns([0.12, 0.88])

        with col1:
            st.markdown(
                f"<div style='font-size:18px;color:"
                f"{'#16A34A' if completed else '#9CA3AF'};"
                f"font-weight:700'>{icon}</div>",
                unsafe_allow_html=True
            )

        with col2:
            st.markdown(
                f"**{label}**  "
                f"<span style='font-size:11px;color:"
                f"{'#16A34A' if completed else '#9CA3AF'}'>"
                f"{status}</span>",
                unsafe_allow_html=True
            )
            if description:
                st.caption(description)

def activate(df,name,species='Sheep'):
    # A sidebar upload is a temporary working copy until explicitly saved to a project.
    from platform_core.workspace_session import clear_dataset_analysis_state
    clear_dataset_analysis_state(st.session_state)
    st.session_state.pop('active_dataset_id', None)
    st.session_state.pop('active_dataset_name', None)
    from platform_core.workspace_session import set_workspace_query_params
    set_workspace_query_params(st.query_params, st.session_state.get('active_project_id'), None)
    st.session_state['data']=df
    st.session_state['raw_data_snapshot']=df.copy(deep=True)
    st.session_state['cleaning_log']=[]
    st.session_state['data_name']=name
    st.session_state['roles']=infer_species_roles(df.columns,species)
    st.session_state['species']=species
    st.session_state['dataset_profile']=inspect_dataset(df,species)
    from analysis_engine.research_intelligence import dataframe_fingerprint
    fingerprint=dataframe_fingerprint(df)[:16]
    catalogue=st.session_state.setdefault('dataset_catalogue',{})
    catalogue[fingerprint]={'name':name,'data':df.copy(),'species':species}
    st.session_state['active_dataset_key']=fingerprint

# Use the same compact grouped navigation on the landing page and every analysis page.
from analysis_engine.ui import render_sidebar_navigation
render_sidebar_navigation()

with st.sidebar:
    st.markdown("<div class='section-kicker'>Workspace controls</div>",unsafe_allow_html=True)
    species_labels={p.label:p.key for p in PROFILES.values()}
    selected_species=st.selectbox('Livestock species',list(species_labels),index=list(species_labels.values()).index(st.session_state.get('species','sheep')) if st.session_state.get('species','sheep') in species_labels.values() else 0,key='species_selector')
    st.session_state['species']=species_labels[selected_species]
    st.markdown("<div class='section-kicker'>Dataset</div>",unsafe_allow_html=True)
    upload=st.file_uploader('Import phenotype dataset',type=['csv','parquet','pq','xlsx','xls'],help='Upload CSV, Parquet or Excel data.')
    if upload is not None:
        try:
            upload_bytes = upload.getvalue()
            upload_signature = hashlib.sha256(upload_bytes + species_labels[selected_species].encode("utf-8")).hexdigest()
            if st.session_state.get("_sidebar_upload_signature") != upload_signature:
                activate(load_uploaded_data(upload), upload.name, species_labels[selected_species])
                st.session_state["_sidebar_upload_signature"] = upload_signature
            st.success('Temporary dataset loaded')
            st.caption('This sidebar upload is session-only until you save it to a project. It will not survive a browser refresh by itself.')
            active_project_id = st.session_state.get("active_project_id")
            if active_project_id and st.button("Save upload to active project", key="save_sidebar_upload_to_project", use_container_width=True):
                from platform_core import storage as project_storage
                from platform_core.workspace_session import set_workspace_query_params
                from platform_core.species import infer_species_roles
                working_df = st.session_state["data"]
                working_species = st.session_state.get("species", species_labels[selected_species])
                protocol = st.session_state.get("measurement_protocol", {}) or {}
                saved = project_storage.save_dataset(
                    principal.tenant_id, principal.subject, active_project_id,
                    upload.name, upload_bytes, working_df, working_species, protocol,
                )
                roles = infer_species_roles(working_df.columns, working_species)
                project_storage.save_dataset_configuration(
                    principal.tenant_id, principal.subject, active_project_id,
                    saved["id"], working_species, roles, protocol,
                )
                st.session_state["active_dataset_id"] = saved["id"]
                st.session_state["active_dataset_name"] = upload.name
                st.session_state["roles"] = roles
                set_workspace_query_params(st.query_params, active_project_id, saved["id"])
                st.success("Dataset saved to project storage.")
                st.rerun()
            elif not active_project_id:
                st.info("Open a research project first, then save this upload from the Project Workspace.")
        except Exception as e: st.error(f'Unable to load or save dataset: {e}')
    if st.button('Load example sheep dataset',use_container_width=True):
        activate(pd.read_csv(DATA_PATH),DATA_PATH.name,'sheep');st.rerun()
    catalogue=st.session_state.get('dataset_catalogue',{})
    if catalogue:
        keys=list(catalogue)
        labels={f"{catalogue[k]['name']} · {catalogue[k]['species'].title()}":k for k in keys}
        current=st.session_state.get('active_dataset_key')
        default_label=next((label for label,key in labels.items() if key==current),list(labels)[0])
        selected_label=st.selectbox('Switch active dataset',list(labels),index=list(labels).index(default_label),key='dataset_switcher')
        selected_key=labels[selected_label]
        if selected_key != current:
            from platform_core.workspace_session import clear_dataset_analysis_state
            clear_dataset_analysis_state(st.session_state)
            item=catalogue[selected_key]
            st.session_state['data']=item['data']; st.session_state['data_name']=item['name']; st.session_state['species']=item['species']
            st.session_state['roles']=infer_species_roles(item['data'].columns,item['species']); st.session_state['active_dataset_key']=selected_key
            st.rerun()
        st.success(f"Active · {len(st.session_state['data']):,} records")
        st.caption(st.session_state.get('data_name','Dataset loaded'))
        if st.button('Clear active dataset',use_container_width=True):
            for k in ['data','data_name','roles','dataset_profile','active_dataset_key']: st.session_state.pop(k,None)
            st.rerun()
    else:
        st.info('Import a dataset or load the example dataset to begin.')
    st.markdown("<div class='section-kicker'>Analysis readiness</div>",unsafe_allow_html=True)
    has_data='data' in st.session_state
    mapped=bool(st.session_state.get('roles',{}).get('animal_id')) if has_data else False
    has_derived=bool(st.session_state.get('phenotype_definitions')) if has_data else False
    progress_step('Dataset imported',has_data,'Ready to inspect' if has_data else 'Import a CSV or Parquet file')
    progress_step('Animal ID mapped',mapped,'Needed for animal-level validation' if mapped else 'Map Animal ID in Data management')
    progress_step('Derived phenotypes',has_derived,'Formula registry available' if has_derived else 'Optional: create a phenotype')
    st.divider(); st.caption(f"Signed in: {principal.email} • {principal.role}"); st.caption(f"Tenant: {principal.tenant_id} • {principal.auth_source}")

header('Methane Phenotype Analytics','A reproducible workspace for methane phenotype quality control, statistical inference and predictive modelling.')
if 'data' not in st.session_state:
    st.markdown("<div class='hero'><span class='tag'>RESEARCH WORKSPACE</span><h1>Methane Phenotype Analytics</h1><p>A guided scientific environment for measurement quality, phenotype discovery, statistical inference, machine learning and reproducible livestock methane research.</p></div>",unsafe_allow_html=True)
    st.subheader("Start or resume a research project")
    st.write("Create a new project, reopen a saved project, or import a portable project archive. Project datasets and saved measurement configurations are restored from persistent workspace storage.")
    p1, p2, p3 = st.columns(3)
    with p1: st.page_link("pages/00_Project_Workspace.py", label="Open or resume a project", icon="🗂️", use_container_width=True)
    with p2: st.page_link("pages/00_Project_Workspace.py", label="Create a new project", icon="➕", use_container_width=True)
    with p3: st.page_link("pages/00_Project_Workspace.py", label="Import project archive", icon="📥", use_container_width=True)
    a,b,c=st.columns(3)
    with a: st.markdown("<div class='workflow-card'><div class='step'>01 · DATA & MEASUREMENT</div><h3>Establish data readiness</h3><p>Map animal identifiers, methane outcomes, recording duration, measurement units, instrument and calibration metadata.</p></div>",unsafe_allow_html=True)
    with b: st.markdown("<div class='workflow-card'><div class='step'>02 · PHENOTYPE EVIDENCE</div><h3>Evaluate candidate traits</h3><p>Assess distributions, missingness, repeatability, duration sensitivity, biological associations and robustness.</p></div>",unsafe_allow_html=True)
    with c: st.markdown("<div class='workflow-card'><div class='step'>03 · MODELLING & REPORTING</div><h3>Build reproducible evidence</h3><p>Compare conventional and animal-grouped ML approaches, validate findings and export research outputs.</p></div>",unsafe_allow_html=True)
    st.markdown("### Research workflow")
    st.caption("Navigate the platform in the same sequence used to develop, validate and report a methane phenotype study.")
    workflow = [
        ("01 · Research workspace", "Projects, datasets, study readiness and analysis history.", "pages/00_Project_Workspace.py", "🗂️"),
        ("02 · Data preparation", "Import, quality control, protocol configuration and phenotype construction.", "pages/24_Data_Preparation_Studio.py", "🧹"),
        ("03 · Phenotype discovery", "Distributions, descriptive evidence, group comparisons and PCA.", "pages/02_Descriptive_Analysis.py", "🔬"),
        ("04 · Statistical inference", "Mixed models, reliability, allometry and equivalence testing.", "pages/03_Statistical_Models.py", "📐"),
        ("05 · Machine learning", "Benchmarking, animal-grouped validation and explainability.", "pages/34_Advanced_ML_Explainability.py", "🤖"),
        ("06 · Longitudinal & emitter analysis", "Animal trajectories, emitter persistence and transitions.", "pages/20_Longitudinal_Emitter_Tracking.py", "🔁"),
        ("07 · Advanced research", "Robustness, forecasting, harmonisation and advanced research tools.", "pages/30_Advanced_Research_Analytics.py", "🧪"),
        ("08 · Scientific reporting", "Publication outputs, reproducibility manifests and exports.", "pages/27_Scientific_Publication_Suite.py", "📚"),
    ]
    for start in range(0, len(workflow), 2):
        left, right = st.columns(2)
        for col, item in zip((left, right), workflow[start:start+2]):
            title, description, target, icon = item
            with col:
                with st.container(border=True):
                    st.markdown(f"**{icon} {title}**")
                    st.caption(description)
                    st.page_link(target, label="Open section", use_container_width=True)
    st.page_link("pages/28_Research_Intelligence.py",label="Open research command centre",icon="🧭",use_container_width=True)
    st.markdown("<div class='panel'><b>Scientific guardrails</b><p class='muted'>Keep repeated observations from the same animal together during model validation. Sensor concentration and AUC are not methane mass flux (e.g. g/day) without validated calibration. Flagged observations require review; automated QC must not silently remove records.</p></div>",unsafe_allow_html=True)
    st.stop()

df=st.session_state['data']; prof=dataset_profile(df); roles=st.session_state.get('roles',infer_roles(df))
animal=roles.get('animal_id'); breed=roles.get('breed'); round_col=roles.get('round')
header('Dataset overview',f"{st.session_state.get('data_name','Active dataset')}  •  Species: {st.session_state.get('species','sheep').title()}")
profile=inspect_dataset(df,st.session_state.get('species','sheep'))
with st.expander('Species adapter and protocol readiness'):
    st.write(profile['species_adapter_note'])
    for issue in validate_species_dataset(df,st.session_state.get('species','sheep')): st.warning(issue)
    st.caption('Species-specific phenotype semantics, units, calibration and QC limits must be confirmed by the study team before cross-species comparisons.')
metric_row([('RECORDS',f"{len(df):,}",'Rows in active dataset'),('VARIABLES',f"{df.shape[1]:,}",'Columns in active dataset'),('UNIQUE ANIMALS',f"{df[animal].nunique():,}" if animal in df else 'Not mapped','Distinct animal identifiers'),('MISSING CELLS',f"{prof['missing_percent']:.2f}%",'Percentage of all cells missing')])

# Executive research dashboard: distinguish records from independent animals.
n_animals = int(df[animal].nunique()) if animal and animal in df.columns else None
repeated_animals = int((df.groupby(animal).size() >= 2).sum()) if animal and animal in df.columns else None
n_rounds = int(df[round_col].nunique()) if round_col and round_col in df.columns else None
dup_rows = int(df.duplicated().sum())
numeric_frame = df.select_dtypes(include="number")
nonfinite = int(np.isinf(numeric_frame.to_numpy(dtype=float, na_value=np.nan)).sum()) if not numeric_frame.empty else 0
st.subheader("Study structure")
s1, s2, s3, s4 = st.columns(4)
s1.metric("Repeated animals", f"{repeated_animals:,}" if repeated_animals is not None else "Not mapped", help="Animals with at least two records; not necessarily complete across all rounds.")
s2.metric("Measurement rounds", f"{n_rounds:,}" if n_rounds is not None else "Not mapped")
s3.metric("Exact duplicate rows", f"{dup_rows:,}")
s4.metric("Non-finite numeric cells", f"{nonfinite:,}")
q1, q2 = st.columns([1.2, 1])
with q1:
    st.markdown("**Recommended next actions**")
    st.page_link("pages/01_Data_Quality_QC_Centre.py", label="Open Data Quality & QC Centre", icon="🧹")
    st.page_link("pages/16_Species_Protocol_Configuration.py", label="Confirm species and measurement protocol", icon="🐑")
    st.page_link("pages/33_Reliability_and_Agreement.py", label="Assess repeatability and measurement agreement", icon="📏")
    st.page_link("pages/34_Advanced_ML_Explainability.py", label="Run animal-grouped predictive validation", icon="🤖")
with q2:
    st.markdown("**Interpretation safeguards**")
    st.caption("• The animal is usually the independent biological unit, not each measurement row.")
    st.caption("• Repeated measurements must remain grouped during model validation.")
    st.caption("• Sensor concentration and AUC are not methane mass flux without validated calibration.")
    st.caption("• QC flags should prompt review; do not silently delete observations.")
from analysis_engine.research_intelligence import dataset_readiness
readiness=dataset_readiness(df,roles,st.session_state.get("measurement_protocol",{}))
st.subheader("Research readiness")
rc1,rc2=st.columns([1,3])
readiness_pct=readiness["readiness_pct"]
rc1.metric("Readiness checklist",f"{readiness_pct:.0f}%")
rc2.progress(readiness_pct/100)
st.caption("Checklist covers mapped identifiers, outcome, measurement metadata, recording structure and duplicate rows; it is not a scientific certification.")
st.page_link("pages/28_Research_Intelligence.py",label="Open research command centre for QC, calibration and phenotype evidence",icon="🧭")
left,right=st.columns([1.25,1])
with left:
    st.subheader('Phenotype distribution')
    candidate=[c for c in ['mean_methane','AUC_full','AUC_peaks','AUC_per_sec'] if c in df.columns]
    nums=df.select_dtypes('number').columns.tolist()
    if nums:
        y=st.selectbox('Numeric phenotype / variable',candidate or nums,key='overview_y')
        fig=numeric_distribution(df,y);st.plotly_chart(fig,use_container_width=True)
with right:
    st.subheader('Missingness by variable')
    st.plotly_chart(missingness_plot(df),use_container_width=True)
    st.subheader('Dataset quality checks')
    issues=validate_dataset(df)
    checks=[('No exact duplicate rows',df.duplicated().sum()==0,f"{df.duplicated().sum()} duplicate rows"),('Animal ID detected',bool(animal),str(animal or 'Map in Data Management')),('Methane variable detected',bool(roles.get('methane')),str(roles.get('methane') or 'Map in Data Management'))]
    for label,ok,detail in checks:
        st.write(('✅' if ok else '⚠️')+f' **{label}** — {detail}')
if len(nums)>1:
    st.subheader('Numeric variable correlation')
    st.plotly_chart(correlation_plot(df[nums[:min(18,len(nums))]]),use_container_width=True)
st.info('Scientific note: sensor-derived methane concentration and AUC are phenotype signal proxies. Do not report them as methane mass flux (e.g. g/day) without a validated calibration model. Repeated animal records must remain grouped in validation.')
