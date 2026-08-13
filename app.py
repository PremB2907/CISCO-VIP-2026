import streamlit as st
import os
import pandas as pd
from dotenv import load_dotenv

# Set page layout and configuration first (must be the first Streamlit command)
st.set_page_config(
    page_title="NetSage AI - Cisco Troubleshooter",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom css for dark mode & clean styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400;1,700&family=Syne:wght@700;800&display=swap');

    /* Global Font Override */
    html, body, [class*="css"], .stMarkdown, .stText, p, span, li, a, label {
        font-family: 'Space Mono', monospace !important;
        color: #E2E8F0 !important;
    }

    h1, h2, h3, h4, h5, h6, [data-testid="stHeader"] {
        font-family: 'Syne', sans-serif !important;
        font-weight: 800 !important;
        text-transform: uppercase;
        color: #FF5F1F !important; /* Cyber Orange */
    }

    /* Grid layout background */
    .stApp {
        background-color: #0A0D10 !important;
        background-image: radial-gradient(#1E2638 1.5px, transparent 1.5px) !important;
        background-size: 24px 24px !important;
    }

    /* Neo-Brutalist metric blocks and containers */
    div.stAlert, div.stExpander, div[data-testid="stMetric"], .stDataFrame, div[data-testid="stExpander"] {
        border: 3px solid #000000 !important;
        box-shadow: 6px 6px 0px 0px #00FF66 !important; /* Cyber green flat shadow */
        border-radius: 0px !important;
        background-color: #121820 !important;
    }

    /* Metric internal text color */
    div[data-testid="stMetric"] label, div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #00FF66 !important;
        font-family: 'Space Mono', monospace !important;
    }

    /* KPI custom cards */
    .kpi-card {
        background-color: #121820;
        padding: 20px;
        border: 3px solid #000000;
        border-radius: 0px;
        box-shadow: 6px 6px 0px 0px #00FF66; /* Neo Green */
        margin-bottom: 15px;
    }
    .kpi-card-warning {
        background-color: #121820;
        padding: 20px;
        border: 3px solid #000000;
        border-radius: 0px;
        box-shadow: 6px 6px 0px 0px #FFFF00; /* Neo Yellow */
        margin-bottom: 15px;
    }
    .kpi-card-danger {
        background-color: #121820;
        padding: 20px;
        border: 3px solid #000000;
        border-radius: 0px;
        box-shadow: 6px 6px 0px 0px #FF3366; /* Cyber Red */
        margin-bottom: 15px;
    }
    .flow-step {
        background-color: #121820;
        padding: 12px;
        border: 3px solid #000000;
        border-radius: 0px;
        box-shadow: 4px 4px 0px 0px #00E5FF; /* Cyan shadow */
        text-align: center;
        font-weight: bold;
        font-family: 'Space Mono', monospace;
    }

    /* Inputs fields styling */
    div[data-baseweb="input"], div[data-baseweb="textarea"], textarea {
        border: 3px solid #000000 !important;
        border-radius: 0px !important;
        background-color: #0F141C !important;
        color: #00FF66 !important;
        box-shadow: 4px 4px 0px 0px #00E5FF !important; /* Cyan */
    }

    /* Override buttons to be brutalist blocky */
    .stButton > button, div[data-testid="stFormSubmitButton"] > button {
        border: 3px solid #000000 !important;
        border-radius: 0px !important;
        background-color: #FF5F1F !important; /* Cyber Orange */
        color: #000000 !important;
        font-weight: 800 !important;
        text-transform: uppercase !important;
        box-shadow: 5px 5px 0px 0px #000000 !important;
        transition: all 0.1s ease !important;
    }

    .stButton > button:hover {
        background-color: #00FF66 !important; /* Cyber Green */
        color: #000000 !important;
        transform: translate(3px, 3px) !important;
        box-shadow: 2px 2px 0px 0px #000000 !important;
    }

    /* Sidebar customize */
    section[data-testid="stSidebar"] {
        border-right: 4px solid #000000 !important;
        background-color: #0E1217 !important;
    }
    
    /* Divider line */
    hr {
        border-top: 3px solid #000000 !important;
        box-shadow: 0px 4px 0px 0px #FF5F1F !important;
        margin: 25px 0 !important;
    }
</style>
""", unsafe_allow_html=True)

# Load environment
load_dotenv()

# Import views & analytics
from ui.case_view import render_case_view
from ui.diagnosis_view import render_diagnosis_view
from ui.review_view import render_review_view
from dashboard.analytics import get_analytics_metrics, load_data, generate_category_chart, generate_severity_chart, generate_osi_chart, generate_agreement_chart, generate_rule_failure_chart

# Initialize navigation session state if not set
if "navigation" not in st.session_state:
    st.session_state["navigation"] = "🏠 Overview"

def render_overview():
    st.header("🏠 System Overview")
    st.write("Welcome to **NetSage AI**, an AI-Assisted Cisco network troubleshooting workspace designed for human-in-the-loop validation of lab environments.")
    
    metrics = get_analytics_metrics()
    
    # KPI Section
    col_kpi1, col_kpi2, col_kpi3, col_kpi4, col_kpi5 = st.columns(5)
    with col_kpi1:
        st.markdown(f"""
        <div class="kpi-card">
            <span style="font-size: 0.9rem; color: #888;">TOTAL CASES</span><br>
            <span style="font-size: 2rem; font-weight: bold;">{metrics['total_cases']}</span>
        </div>
        """, unsafe_allow_html=True)
    with col_kpi2:
        st.markdown(f"""
        <div class="kpi-card">
            <span style="font-size: 0.9rem; color: #888;">CATEGORIES</span><br>
            <span style="font-size: 2rem; font-weight: bold;">{metrics['categories_count']}</span>
        </div>
        """, unsafe_allow_html=True)
    with col_kpi3:
        st.markdown(f"""
        <div class="kpi-card-warning">
            <span style="font-size: 0.9rem; color: #888;">AI AGREEMENT RATE</span><br>
            <span style="font-size: 2rem; font-weight: bold;">{metrics['agreement_rate']:.1f}%</span>
        </div>
        """, unsafe_allow_html=True)
    with col_kpi4:
        st.markdown(f"""
        <div class="kpi-card-danger">
            <span style="font-size: 0.9rem; color: #888;">HUMAN CORRECTIONS</span><br>
            <span style="font-size: 2rem; font-weight: bold;">{metrics['human_corrections']}</span>
        </div>
        """, unsafe_allow_html=True)
    with col_kpi5:
        st.markdown(f"""
        <div class="kpi-card-danger">
            <span style="font-size: 0.9rem; color: #888;">HIGH SEVERITY</span><br>
            <span style="font-size: 2rem; font-weight: bold;">{metrics['high_severity_count']}</span>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("---")
    
    # E-to-E Pipeline Flow Chart
    st.subheader("⚙️ Troubleshooting Pipeline Workflow")
    st.write("NetSage AI uses a dual-engine architecture: AI-driven diagnostic deduction combined with deterministic configuration checks.")
    
    flow_cols = st.columns(7)
    with flow_cols[0]:
        st.markdown('<div class="flow-step">1. Symptoms</div>', unsafe_allow_html=True)
    with flow_cols[1]:
        st.markdown('<div class="flow-step">2. Evidence</div>', unsafe_allow_html=True)
    with flow_cols[2]:
        st.markdown('<div class="flow-step">3. AI Diagnosis</div>', unsafe_allow_html=True)
    with flow_cols[3]:
        st.markdown('<div class="flow-step">4. Rule Checker</div>', unsafe_allow_html=True)
    with flow_cols[4]:
        st.markdown('<div class="flow-step">5. Human Review</div>', unsafe_allow_html=True)
    with flow_cols[5]:
        st.markdown('<div class="flow-step">6. Fix Plan</div>', unsafe_allow_html=True)
    with flow_cols[6]:
        st.markdown('<div class="flow-step">7. Verification</div>', unsafe_allow_html=True)
        
    st.markdown("---")
    
    # Demo Mode Quick Launch
    st.subheader("🚀 Demo Mode Quick-Launch")
    st.write("Click a button below to load an excellent end-to-end Packet Tracer lab scenario into the diagnosis interface.")
    
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        if st.button("🔌 Launch Demo Case: Inter-VLAN Routing Mismatch (INTERVLAN_01)", width="stretch"):
            cases_df = pd.read_csv("data/cases.csv")
            case_data = cases_df[cases_df["case_id"] == "INTERVLAN_01"].iloc[0]
            st.session_state["active_case_id"] = "INTERVLAN_01"
            st.session_state["active_symptom"] = case_data["symptom"]
            st.session_state["active_topology"] = case_data["topology_note"]
            st.session_state["active_show_outputs"] = case_data["show_outputs"]
            st.session_state["active_optional_config"] = ""
            st.session_state["navigation"] = "🔍 Diagnose Case"
            st.rerun()
            
    with col_d2:
        if st.button("🛡️ Launch Demo Case: ACL Traffic Blocking (ACL_01)", width="stretch"):
            cases_df = pd.read_csv("data/cases.csv")
            case_data = cases_df[cases_df["case_id"] == "ACL_01"].iloc[0]
            st.session_state["active_case_id"] = "ACL_01"
            st.session_state["active_symptom"] = case_data["symptom"]
            st.session_state["active_topology"] = case_data["topology_note"]
            st.session_state["active_show_outputs"] = case_data["show_outputs"]
            st.session_state["active_optional_config"] = ""
            st.session_state["navigation"] = "🔍 Diagnose Case"
            st.rerun()


def render_analytics():
    st.header("📊 Performance & Analytics Dashboard")
    st.write("Visualizations displaying overall dataset distribution, rule check failures, and human-in-the-loop approval metrics.")
    
    cases_df, history_df, rai_log_df = load_data()
    metrics = get_analytics_metrics()
    
    col_k1, col_k2, col_k3 = st.columns(3)
    col_k1.metric("Total Diagnoses Run", len(history_df) if not history_df.empty else 0)
    col_k2.metric("AI Agreement Rate", f"{metrics['agreement_rate']:.1f}%")
    col_k3.metric("Reviewer Registry Logs", metrics["total_reviewed"])

    st.markdown("---")
    
    # Graphs in Grid
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.plotly_chart(generate_category_chart(cases_df), width="stretch")
    with col_g2:
        st.plotly_chart(generate_severity_chart(cases_df), width="stretch")
        
    col_g3, col_g4 = st.columns(2)
    with col_g3:
        st.plotly_chart(generate_osi_chart(cases_df), width="stretch")
    with col_g4:
        st.plotly_chart(generate_agreement_chart(rai_log_df), width="stretch")
        
    st.plotly_chart(generate_rule_failure_chart(history_df), width="stretch")


def render_responsible_ai():
    st.header("🛡️ Responsible AI & Correction Log")
    st.write("In complex network environments, AI models can hallucinate or overlook configuration specifics. Review the preloaded cases designed to check AI reliability and inspect the correction log.")
    
    # Discussion
    with st.expander("📖 Why Human-in-the-Loop Oversight is Mandatory", expanded=True):
        st.markdown("""
        * **Safety First**: Pushing incorrect configurations to production network devices can result in widespread network outages, routing loops, or security breaches.
        * **Anchoring on Evidence**: Deterministic check engines analyze configurations with absolute certainty, catching basic mistakes that an LLM might miss, while the LLM offers semantic analysis.
        * **The Correction Loop**: Logging edits and rejections helps model architects trace systemic blindspots and improve future performance.
        """)
        
    st.subheader("⚠️ Preloaded AI Blindspot Scenarios (Intentionally Incorrect Diagnoses)")
    st.write("These 5 scenarios simulate situations where a naive AI analysis would result in an incorrect or incomplete diagnosis, requiring a human reviewer to override the recommendation.")
    
    rai_scenarios = [
        {
            "id": "RAI_01",
            "title": "AI Diagnoses ACL issue, but actually a Routing Issue",
            "desc": "The AI model is distracted by the presence of a SECURE_ACL configuration and blames it for dropping packets, neglecting the fact that the route itself is missing from the routing table and the ACL deny count is zero.",
            "command": "show ip route"
        },
        {
            "id": "RAI_02",
            "title": "AI Diagnoses DNS Server Offline, but actually a DHCP Scope Mismatch",
            "desc": "The AI blames a server crash because lookup requests time out. However, the client is configured with a wrong DNS IP because the DHCP pool configuration contains a typo in the dns-server IP.",
            "command": "show running-config | section ip dhcp pool"
        },
        {
            "id": "RAI_03",
            "title": "AI Diagnoses VLAN Mismatch, but actually an Interface Shutdown",
            "desc": "The AI asserts a trunk mismatch because ports are allocated to VLAN 10. It fails to notice that the client's physical port is administratively shut down.",
            "command": "show ip interface brief"
        },
        {
            "id": "RAI_04",
            "title": "AI Diagnoses NAT Address Exhaustion, but inside/outside Interfaces are Reversed",
            "desc": "The AI blames a dynamic pool address exhaustion because translations count is zero. It fails to check the interface configs, where 'ip nat inside' and 'ip nat outside' commands are swapped.",
            "command": "show running-config"
        },
        {
            "id": "RAI_05",
            "title": "AI Diagnoses Route Missing, but actually an ACL Blocking Traffic",
            "desc": "The AI declares a routing failure because it assumes a remote subnet is unreachable. It overlooks an active access list explicitly blocking the client's IP.",
            "command": "show access-lists"
        }
    ]
    
    for sc in rai_scenarios:
        with st.container():
            st.markdown(f"#### **{sc['id']}: {sc['title']}**")
            st.write(sc['desc'])
            st.markdown(f"*Expected correction command to run:* `{sc['command']}`")
            if st.button(f"Load blindspot case {sc['id']}", key=f"btn_{sc['id']}"):
                cases_df = pd.read_csv("data/cases.csv")
                case_data = cases_df[cases_df["case_id"] == sc["id"]].iloc[0]
                st.session_state["active_case_id"] = sc["id"]
                st.session_state["active_symptom"] = case_data["symptom"]
                st.session_state["active_topology"] = case_data["topology_note"]
                st.session_state["active_show_outputs"] = case_data["show_outputs"]
                st.session_state["active_optional_config"] = ""
                st.session_state["navigation"] = "🔍 Diagnose Case"
                st.success(f"Case {sc['id']} loaded! Trigger diagnosis to test AI correction.")
                st.rerun()
            st.markdown("---")


def render_about():
    st.header("ℹ️ About NetSage AI")
    st.markdown("""
    ### **NetSage AI - Cisco Packet Tracer Troubleshooting Assistant**
    
    This application is an educational prototype developed for a **Cisco Network Engineering Internship Project**.
    It assists junior network administrators in bridging the gap between symptoms and configuration faults in Cisco lab networks.
    
    #### **Features**
    * **30+ Preloaded Labs**: Spanning VLAN, IP/Gateway, DHCP, DNS, Static Routing, Inter-VLAN Routing, ACL, NAT, and Wireless.
    * **Dual Diagnostics**: An LLM-driven core diagnoses semantic problems, while a deterministic rule checker checks configuration thresholds.
    * **Human-in-the-Loop Safeguard**: Prevents modifications from being applied autonomously. Every diagnosis must be reviewed and registry-logged.
    * **Registry Logging**: Tracks agreement rate, edits, and rejections.
    
    #### **Tech Stack**
    * Python 3.11+
    * Streamlit (UI Framework)
    * Plotly (Visualizations)
    * OpenAI SDK (API Connector)
    * Pytest (Verification)
    """)


# Main layout
st.title("NetSage AI 🔍")
st.caption("AI-Assisted Cisco Network Troubleshooting with Human Review")

# Sidebar navigation
st.sidebar.title("Navigation")
menu_selection = st.sidebar.radio(
    "Select View",
    [
        "🏠 Overview",
        "🔍 Diagnose Case",
        "📂 Case Library",
        "🧑💻 Human Review",
        "📊 Analytics",
        "🛡 Responsible AI",
        "ℹ About"
    ],
    index=["🏠 Overview", "🔍 Diagnose Case", "📂 Case Library", "🧑💻 Human Review", "📊 Analytics", "🛡 Responsible AI", "ℹ About"].index(st.session_state["navigation"])
)

# Keep navigation synced with buttons in views
st.session_state["navigation"] = menu_selection

# Render selected page
if menu_selection == "🏠 Overview":
    render_overview()
elif menu_selection == "🔍 Diagnose Case":
    render_diagnosis_view()
elif menu_selection == "📂 Case Library":
    render_case_view()
elif menu_selection == "🧑💻 Human Review":
    render_review_view()
elif menu_selection == "📊 Analytics":
    render_analytics()
elif menu_selection == "🛡 Responsible AI":
    render_responsible_ai()
elif menu_selection == "ℹ About":
    render_about()
