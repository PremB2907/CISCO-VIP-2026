import streamlit as st
import pandas as pd
import os

def render_case_view():
    st.header("📂 Case Library")
    st.write("Browse and inspect the preloaded troubleshooting cases. Select any case to load it into the **Diagnose Case** panel.")
    
    if not os.path.exists("data/cases.csv"):
        st.error("Case database `data/cases.csv` not found. Please run case generator.")
        return

    # Load cases
    df = pd.read_csv("data/cases.csv")
    
    # Filtering UI
    col1, col2, col3 = st.columns(3)
    with col1:
        categories = ["All"] + sorted(list(df["category"].unique()))
        selected_cat = st.selectbox("Filter by Category", categories)
    with col2:
        severities = ["All"] + sorted(list(df["severity"].unique()))
        selected_sev = st.selectbox("Filter by Severity", severities)
    with col3:
        layers = ["All"] + sorted(list(df["expected_osi_layer"].unique()))
        selected_layer = st.selectbox("Filter by OSI Layer", layers)
        
    # Apply filters
    filtered_df = df.copy()
    if selected_cat != "All":
        filtered_df = filtered_df[filtered_df["category"] == selected_cat]
    if selected_sev != "All":
        filtered_df = filtered_df[filtered_df["severity"] == selected_sev]
    if selected_layer != "All":
        filtered_df = filtered_df[filtered_df["expected_osi_layer"] == selected_layer]
        
    st.markdown(f"**Found {len(filtered_df)} troubleshooting cases matching criteria.**")
    
    # Short summary table
    display_df = filtered_df[["case_id", "title", "category", "severity", "expected_osi_layer", "concept_tag"]]
    display_df.columns = ["ID", "Title", "Category", "Severity", "OSI Layer", "Concept"]
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # Case Selector
    st.markdown("---")
    st.subheader("🔍 Case Inspector")
    selected_id = st.selectbox("Select a Case to Inspect", filtered_df["case_id"].tolist())
    
    if selected_id:
        case_data = filtered_df[filtered_df["case_id"] == selected_id].iloc[0]
        
        st.markdown(f"### **{case_data['title']}**")
        
        col_c1, col_c2, col_c3 = st.columns(3)
        col_c1.metric("Category", case_data["category"])
        col_c2.metric("Severity", case_data["severity"])
        col_c3.metric("OSI Layer", case_data["expected_osi_layer"])
        
        with st.expander("📝 Symptom", expanded=True):
            st.info(case_data["symptom"])
            
        with st.expander("📐 Topology Notes", expanded=True):
            st.write(case_data["topology_note"])
            
        with st.expander("💻 Show Commands Output", expanded=False):
            st.code(case_data["show_outputs"], language="text")
            
        st.markdown(f"**Expected Fault/Root Cause:** *{case_data['expected_fault']}*")
        st.markdown(f"**Expected Fix:**\n```\n{case_data['expected_fix']}\n```")
        
        # Load button
        if st.button("🚀 Load Case into Diagnostic Workspace", key=f"btn_load_{selected_id}"):
            st.session_state["active_case_id"] = case_data["case_id"]
            st.session_state["active_symptom"] = case_data["symptom"]
            st.session_state["active_topology"] = case_data["topology_note"]
            st.session_state["active_show_outputs"] = case_data["show_outputs"]
            st.session_state["active_optional_config"] = ""
            st.session_state["navigation"] = "🔍 Diagnose Case"
            st.success(f"Case {case_data['case_id']} loaded! Switch to 'Diagnose Case' page to run diagnostics.")
            st.rerun()
