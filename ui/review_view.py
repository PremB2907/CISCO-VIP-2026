import streamlit as st
import pandas as pd
import os

def render_review_view():
    st.header("🧑💻 Human Review Registry")
    st.write("This registry tracks all human-in-the-loop oversight actions, storing whether the AI diagnosis was accepted, corrected (edited), or rejected.")
    
    log_file = "data/responsible_ai_log.csv"
    if not os.path.exists(log_file) or os.stat(log_file).st_size == 0:
        st.info("No reviews have been logged yet. Complete a diagnosis and submit your review to populate this log.")
        return
        
    df = pd.read_csv(log_file)
    
    # Decisions Filter
    choices = ["All", "ACCEPT", "EDIT", "REJECT"]
    selected_decision = st.selectbox("Filter Registry by Decision", choices)
    
    filtered_df = df.copy()
    if selected_decision != "All":
        filtered_df = filtered_df[filtered_df["human_decision"] == selected_decision]
        
    st.markdown(f"**Found {len(filtered_df)} recorded review logs.**")
    
    # Display table
    # Formatting dates
    try:
        filtered_df["timestamp"] = pd.to_datetime(filtered_df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        pass
        
    st.dataframe(
        filtered_df,
        column_config={
            "case_id": "Case ID",
            "ai_root_cause": "AI Root Cause",
            "human_decision": st.column_config.SelectboxColumn("Decision", options=["ACCEPT", "EDIT", "REJECT"]),
            "final_root_cause": "Final Corrected Root Cause",
            "reviewer_comment": "Reviewer Comment",
            "timestamp": "Timestamp"
        },
        use_container_width=True,
        hide_index=True
    )
    
    # Export capability
    csv_data = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Export Review Log as CSV",
        data=csv_data,
        file_name="responsible_ai_log_export.csv",
        mime="text/csv",
        use_container_width=True
    )
