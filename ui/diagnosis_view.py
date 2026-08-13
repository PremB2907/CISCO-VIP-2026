import streamlit as st
import json
import os
import csv
from datetime import datetime
from engine.ai_diagnoser import NetSageDiagnoser
from engine.rule_checker import run_rule_checks
from engine.validator import validate_ai_response

def check_disagreements(ai_data, rule_results) -> list:
    """Detects discrepancies between AI findings and deterministic rule failures."""
    disagreements = []
    
    # Get failed rules
    failed_rules = [r for r in rule_results["rule_checks"] if r["status"] == "FAIL"]
    ai_cause_lower = ai_data.root_cause.lower()
    ai_osi_lower = ai_data.osi_layer.lower()
    
    # 1. Check if rule checker found interface down but AI missed Layer 1
    if any(r["rule"] == "interface_down" for r in failed_rules):
        if "interface" not in ai_cause_lower and "layer 1" not in ai_osi_lower:
            disagreements.append("Rule Checker detected a physical interface down, but AI did not identify it as the root cause or Layer 1 issue.")
            
    # 2. Check if rule checker found gateway mismatch but AI missed default gateway
    if any(r["rule"] == "gateway_mismatch" for r in failed_rules):
        if "gateway" not in ai_cause_lower:
            disagreements.append("Rule Checker detected a default gateway configuration error, but the AI did not explicitly flag it.")

    # 3. Check if rule checker found missing route but AI blamed ACL or something else
    if any(r["rule"] == "missing_route" for r in failed_rules):
        if "route" not in ai_cause_lower and "routing" not in ai_cause_lower:
            disagreements.append("Rule Checker detected a missing routing table entry, but the AI blamed other layers or issues (e.g. ACL).")

    # 4. Check if rule checker found duplicate IP address but AI missed it
    if any(r["rule"] == "duplicate_ip" for r in failed_rules):
        if "duplicate" not in ai_cause_lower and "conflict" not in ai_cause_lower:
            disagreements.append("Rule Checker detected a duplicate IP address conflict, which the AI diagnosis did not prioritize.")
            
    # 5. Check if rule checker found trunk/VLAN issue but AI layer is not Layer 2
    if any(r["rule"] in ["trunk_problems", "missing_vlan"] for r in failed_rules):
        if "layer 2" not in ai_osi_lower and "vlan" not in ai_cause_lower and "trunk" not in ai_cause_lower:
            disagreements.append("Rule Checker detected a Layer 2 VLAN/trunk configuration error, but the AI did not associate it with Layer 2.")

    # 6. Check if rule checker found DHCP issue but AI blames DNS or other layers
    if any(r["rule"] == "dhcp_problems" for r in failed_rules):
        if "dhcp" not in ai_cause_lower and "relay" not in ai_cause_lower and "ip helper" not in ai_cause_lower:
            disagreements.append("Rule Checker detected a DHCP server or relay configuration failure, but the AI did not point it out.")

    return disagreements

def log_review(case_id: str, ai_root_cause: str, decision: str, final_root_cause: str, comment: str):
    """Saves the human review decision to the responsible AI log CSV."""
    log_file = "data/responsible_ai_log.csv"
    timestamp = datetime.now().isoformat()
    
    # Append to responsible AI log
    row = {
        "case_id": case_id or "CUSTOM",
        "ai_root_cause": ai_root_cause,
        "human_decision": decision.upper(),
        "final_root_cause": final_root_cause,
        "reviewer_comment": comment,
        "timestamp": timestamp
    }
    
    file_exists = os.path.exists(log_file)
    with open(log_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

def log_history(case_id: str, ai_root_cause: str, confidence: float, osi_layer: str, severity: str, rule_status: str):
    """Saves overall run metadata to diagnosis_history.csv."""
    history_file = "data/diagnosis_history.csv"
    timestamp = datetime.now().isoformat()
    
    row = {
        "case_id": case_id or "CUSTOM",
        "timestamp": timestamp,
        "ai_root_cause": ai_root_cause,
        "confidence": confidence,
        "osi_layer": osi_layer,
        "severity": severity,
        "rule_status": rule_status
    }
    
    file_exists = os.path.exists(history_file)
    with open(history_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

def render_diagnosis_view():
    st.header("🔍 Diagnose Case Workspace")
    st.write("Input the network troubleshooting context or paste custom CLI logs to generate a comprehensive AI diagnosis and run independent rule checks.")
    
    # Check if a case was loaded from the library
    if "active_case_id" not in st.session_state:
        st.session_state["active_case_id"] = ""
    if "active_symptom" not in st.session_state:
        st.session_state["active_symptom"] = ""
    if "active_topology" not in st.session_state:
        st.session_state["active_topology"] = ""
    if "active_show_outputs" not in st.session_state:
        st.session_state["active_show_outputs"] = ""
    if "active_optional_config" not in st.session_state:
        st.session_state["active_optional_config"] = ""

    # Inputs
    case_id = st.text_input("Case ID (e.g. VLAN_01, Custom)", st.session_state["active_case_id"])
    symptom = st.text_area("Troubleshooting Symptom", st.session_state["active_symptom"], height=100)
    topology_note = st.text_area("Topology Notes", st.session_state["active_topology"], height=100)
    show_outputs = st.text_area("Cisco 'show' Command Outputs", st.session_state["active_show_outputs"], height=250)
    optional_config = st.text_area("Optional Configuration Information", st.session_state["active_optional_config"], height=100)
    
    col_b1, col_b2 = st.columns(2)
    with col_b1:
        diagnose_clicked = st.button("🔍 Diagnose Network Connection", type="primary", use_container_width=True)
    with col_b2:
        if st.button("🗑 Clear Inputs", use_container_width=True):
            st.session_state["active_case_id"] = ""
            st.session_state["active_symptom"] = ""
            st.session_state["active_topology"] = ""
            st.session_state["active_show_outputs"] = ""
            st.session_state["active_optional_config"] = ""
            st.rerun()

    # Placeholders for results
    if diagnose_clicked:
        if not symptom.strip() or not show_outputs.strip():
            st.error("Please fill in at least the 'Symptom' and 'Show Command Outputs' fields.")
            return
            
        with st.spinner("Analyzing log parameters and querying diagnoser engine..."):
            # 1. Run Rule Checker
            try:
                rule_results = run_rule_checks(symptom, topology_note, show_outputs, optional_config)
            except Exception as e:
                st.error(f"Rule Checker error: {e}")
                rule_results = {"rule_checks": []}
                
            # 2. Get AI Diagnosis
            diagnoser = NetSageDiagnoser()
            ai_raw_response, is_mock = diagnoser.diagnose(case_id, symptom, topology_note, show_outputs, optional_config)
            
            # 3. Validate AI Diagnosis JSON
            is_valid_json, ai_validated_data, validation_error = validate_ai_response(ai_raw_response)
            
            if is_mock:
                st.info("💡 Running in Offline Mock mode (using predefined case dataset fallback).")
            
            if not is_valid_json:
                st.error("❌ AI Diagnosis format validation error.")
                st.warning(validation_error)
                if ai_validated_data:  # If we have partially parsed dictionary
                    st.json(ai_validated_data)
                return
                
            # Store in session state for review actions
            st.session_state["last_diagnosis"] = ai_validated_data
            st.session_state["last_rule_results"] = rule_results
            st.session_state["last_case_id"] = case_id
            st.session_state["review_completed"] = False
            
    # Display results if they exist in session state
    if "last_diagnosis" in st.session_state:
        ai_data = st.session_state["last_diagnosis"]
        rule_results = st.session_state["last_rule_results"]
        last_case_id = st.session_state["last_case_id"]
        
        st.markdown("---")
        st.subheader("📊 Diagnostic Output Summary")
        
        # Key Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("OSI LAYER", ai_data.osi_layer)
        m2.metric("SEVERITY", ai_data.severity)
        
        # Color code confidence
        conf_val = int(ai_data.confidence * 100)
        m3.metric("CONFIDENCE", f"{conf_val}%")
        
        # Rule check overall status
        failed_checks = [r for r in rule_results["rule_checks"] if r["status"] == "FAIL"]
        warn_checks = [r for r in rule_results["rule_checks"] if r["status"] == "WARNING"]
        
        rule_overall = "PASS"
        if failed_checks:
            rule_overall = "FAIL"
        elif warn_checks:
            rule_overall = "WARNING"
            
        m4.metric("RULE CHECKER", rule_overall)

        # Highlight Disagreements
        disagreements = check_disagreements(ai_data, rule_results)
        if disagreements:
            st.warning("⚠️ **Diagnosis Disagreement Detected between AI and Deterministic Rules!**")
            for dis in disagreements:
                st.write(f"- {dis}")
            st.info("Human review is strongly advised to resolve these conflicting indicators.")
            
        # Log History if not already done in this click
        if "logged_history_case" not in st.session_state or st.session_state["logged_history_case"] != last_case_id:
            log_history(
                last_case_id,
                ai_data.root_cause,
                ai_data.confidence,
                ai_data.osi_layer,
                ai_data.severity,
                rule_overall
            )
            st.session_state["logged_history_case"] = last_case_id

        # AI and Rule Checker Side-by-Side
        col_res1, col_res2 = st.columns(2)
        
        with col_res1:
            st.markdown("### 🧠 AI Diagnosis Engine")
            st.markdown(f"**Root Cause:**\n> {ai_data.root_cause}")
            
            st.markdown("**Evidence Cited:**")
            for ev in ai_data.evidence:
                st.write(f"- {ev}")
                
            st.markdown("**Reasoning Summary:**")
            st.write(ai_data.reasoning_summary)
            
            st.markdown("**Next Recommended Command:**")
            st.code(ai_data.next_command, language="text")
            
            st.markdown("**Suggested Fix Steps:**")
            for idx, step in enumerate(ai_data.fix_steps):
                st.markdown(f"{idx+1}. {step}")
                
            if ai_data.alternative_causes:
                st.markdown("**Alternative Causes Considered:**")
                for alt in ai_data.alternative_causes:
                    st.write(f"- {alt}")

        with col_res2:
            st.markdown("### ⚙️ Deterministic Rule Checker")
            for r in rule_results["rule_checks"]:
                status = r["status"]
                sev = r["severity"]
                rule_name = r["rule"].replace("_", " ").title()
                
                if status == "FAIL":
                    st.markdown(f"🔴 **{rule_name}** | **FAIL** ({sev} Severity)")
                    st.error(r["evidence"])
                elif status == "WARNING":
                    st.markdown(f"🟡 **{rule_name}** | **WARNING** ({sev} Severity)")
                    st.warning(r["evidence"])
                elif status == "PASS":
                    st.markdown(f"🟢 **{rule_name}** | **PASS**")
                    st.write(f"*{r['evidence']}*")
                else:
                    st.markdown(f"⚪ **{rule_name}** | **NOT DETERMINED**")
                    st.caption(f"*{r['evidence']}*")
                    
        # Human Review Panel
        st.markdown("---")
        st.subheader("🛡️ Human-in-the-Loop Review System")
        st.markdown("> *AI recommendations are advisory. A human reviewer must approve or correct every diagnosis before a fix can be applied.*")
        
        if st.session_state["review_completed"]:
            st.success("✅ Human review decision successfully logged to the Responsible AI Registry!")
        else:
            comment = st.text_area("Reviewer Comments / Analysis Correction", placeholder="Enter notes or explain adjustments made to the AI diagnosis.")
            
            col_rev1, col_rev2, col_rev3 = st.columns(3)
            
            with col_rev1:
                if st.button("✅ ACCEPT Diagnosis", type="primary", use_container_width=True):
                    log_review(last_case_id, ai_data.root_cause, "ACCEPT", ai_data.root_cause, comment)
                    st.session_state["review_completed"] = True
                    st.rerun()
            with col_rev2:
                # Custom popover/expander for edits
                with st.popover("✏️ EDIT & APPROVE", use_container_width=True):
                    edited_cause = st.text_input("Corrected Root Cause", value=ai_data.root_cause)
                    if st.button("Submit Corrected Diagnosis", use_container_width=True):
                        log_review(last_case_id, ai_data.root_cause, "EDIT", edited_cause, comment)
                        st.session_state["review_completed"] = True
                        st.rerun()
            with col_rev3:
                if st.button("❌ REJECT Diagnosis", use_container_width=True):
                    log_review(last_case_id, ai_data.root_cause, "REJECT", "Rejected / Invalid Diagnosis", comment)
                    st.session_state["review_completed"] = True
                    st.rerun()
