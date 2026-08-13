import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, Optional, Tuple

def load_data() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Loads cases, historical log, and responsible AI correction log data."""
    cases_df = pd.DataFrame()
    history_df = pd.DataFrame()
    rai_log_df = pd.DataFrame()
    
    if os.path.exists("data/cases.csv"):
        cases_df = pd.read_csv("data/cases.csv")
    if os.path.exists("data/diagnosis_history.csv"):
        try:
            history_df = pd.read_csv("data/diagnosis_history.csv")
        except Exception:
            pass
    if os.path.exists("data/responsible_ai_log.csv"):
        try:
            rai_log_df = pd.read_csv("data/responsible_ai_log.csv")
        except Exception:
            pass
            
    return cases_df, history_df, rai_log_df

def get_analytics_metrics() -> Dict[str, Any]:
    """Calculates overall metrics for KPI cards."""
    cases_df, history_df, rai_log_df = load_data()
    
    total_cases = len(cases_df) if not cases_df.empty else 0
    categories_count = cases_df["category"].nunique() if not cases_df.empty else 0
    high_severity_count = len(cases_df[cases_df["severity"].str.upper() == "HIGH"]) if not cases_df.empty else 0
    
    total_reviewed = len(rai_log_df) if not rai_log_df.empty else 0
    accepted_count = len(rai_log_df[rai_log_df["human_decision"].str.upper() == "ACCEPT"]) if not rai_log_df.empty else 0
    edited_count = len(rai_log_df[rai_log_df["human_decision"].str.upper() == "EDIT"]) if not rai_log_df.empty else 0
    rejected_count = len(rai_log_df[rai_log_df["human_decision"].str.upper() == "REJECT"]) if not rai_log_df.empty else 0
    
    agreement_rate = 0.0
    if total_reviewed > 0:
        agreement_rate = (accepted_count / total_reviewed) * 100
        
    human_corrections = edited_count + rejected_count
    
    return {
        "total_cases": total_cases,
        "categories_count": categories_count,
        "high_severity_count": high_severity_count,
        "total_reviewed": total_reviewed,
        "accepted_count": accepted_count,
        "edited_count": edited_count,
        "rejected_count": rejected_count,
        "agreement_rate": agreement_rate,
        "human_corrections": human_corrections
    }

def generate_category_chart(cases_df: pd.DataFrame) -> go.Figure:
    """Generates a bar chart of cases by category."""
    if cases_df.empty:
        return px.bar(title="No case data available")
    
    counts = cases_df["category"].value_counts().reset_index()
    counts.columns = ["Category", "Case Count"]
    
    fig = px.bar(
        counts, 
        x="Category", 
        y="Case Count", 
        title="Troubleshooting Cases by Category",
        color="Category",
        color_discrete_sequence=px.colors.qualitative.Dark24
    )
    fig.update_layout(showlegend=False, template="plotly_dark")
    return fig

def generate_severity_chart(cases_df: pd.DataFrame) -> go.Figure:
    """Generates a donut chart of cases by severity."""
    if cases_df.empty:
        return px.pie(title="No case data available")
        
    counts = cases_df["severity"].value_counts().reset_index()
    counts.columns = ["Severity", "Count"]
    
    fig = px.pie(
        counts, 
        values="Count", 
        names="Severity", 
        hole=0.4, 
        title="Case Severity Distribution",
        color_discrete_sequence=["#EF553B", "#FECB52", "#636EFA"]  # High, Med, Low colors
    )
    fig.update_layout(template="plotly_dark")
    return fig

def generate_osi_chart(cases_df: pd.DataFrame) -> go.Figure:
    """Generates a bar chart of cases by expected OSI Layer."""
    if cases_df.empty:
        return px.bar(title="No case data available")
        
    counts = cases_df["expected_osi_layer"].value_counts().reset_index()
    counts.columns = ["OSI Layer", "Count"]
    
    fig = px.bar(
        counts, 
        x="OSI Layer", 
        y="Count", 
        title="OSI Layer Distribution",
        labels={"Count": "Number of Cases"},
        color="OSI Layer",
        color_discrete_sequence=px.colors.qualitative.Safe
    )
    fig.update_layout(showlegend=False, template="plotly_dark")
    return fig

def generate_agreement_chart(rai_log_df: pd.DataFrame) -> go.Figure:
    """Generates a pie chart of human decision distribution."""
    if rai_log_df.empty:
        # Return a placeholder chart
        fig = go.Figure(go.Pie(labels=["No reviews logged yet"], values=[1], hole=0.4))
        fig.update_layout(title="AI vs Human Agreement Distribution", template="plotly_dark")
        return fig
        
    counts = rai_log_df["human_decision"].value_counts().reset_index()
    counts.columns = ["Decision", "Count"]
    
    # Custom color mapping: Accept (Green), Edit (Yellow), Reject (Red)
    color_map = {"ACCEPT": "#00CC96", "EDIT": "#FECB52", "REJECT": "#EF553B"}
    
    fig = px.pie(
        counts, 
        values="Count", 
        names="Decision", 
        hole=0.4, 
        title="Human Review Decisions (AI Agreement)",
        color="Decision",
        color_discrete_map=color_map
    )
    fig.update_layout(template="plotly_dark")
    return fig

def generate_rule_failure_chart(history_df: pd.DataFrame) -> go.Figure:
    """Generates a bar chart of rule check fails from history."""
    if history_df.empty:
        fig = go.Figure(go.Bar(x=["No checks run yet"], y=[0]))
        fig.update_layout(title="Rule Checker Failures (All-Time)", template="plotly_dark")
        return fig
        
    # Count times the rule checks failed
    # In history, rule_status could be PASS/FAIL/WARNING
    # Let's count rule check failures. To do this, we can search the logs or check rule status column.
    counts = history_df["rule_status"].value_counts().reset_index()
    counts.columns = ["Status", "Count"]
    
    fig = px.bar(
        counts,
        x="Status",
        y="Count",
        title="Rule Verification Success Rate",
        color="Status",
        color_discrete_map={"PASS": "#00CC96", "FAIL": "#EF553B", "WARNING": "#FECB52", "NOT_DETERMINED": "#9B9B9B"}
    )
    fig.update_layout(showlegend=False, template="plotly_dark")
    return fig
