# NetSage AI: End-to-End Demonstration Script

Follow this script to demonstrate the complete functionality of the NetSage AI network troubleshooter.

---

## Scenario A: Preloaded Inter-VLAN Routing Issue (Successful AI Diagnosis)

1. **Launch NetSage AI**: Ensure the app is running and open the web dashboard.
2. **Navigate to Case Library**:
   - Go to `📂 Case Library`.
   - Use the category filter to select `Inter-VLAN Routing`.
   - Locate and click on the case **VLAN Switch Link to Router Not Configured as Trunk (INTERVLAN_04)**.
   - Click `🚀 Load Case into Diagnostic Workspace`.
3. **Run Diagnosis**:
   - The app will redirect you to the `🔍 Diagnose Case` workspace.
   - The symptom and CLI command output are pre-loaded.
   - Click **🔍 Diagnose Network Connection**.
4. **Inspect Results**:
   - Observe that the AI correctly diagnoses: "Switch port Fa0/24 connecting to the router-on-a-stick is configured as an access port (VLAN 1) instead of a trunk port."
   - The rule checker also marks **Trunk Problems** as **FAIL** because it detected access mode.
   - Since both engines agree, no disagreement warnings are shown.
5. **Log Human Approval**:
   - Scroll down to the Human-in-the-Loop Review Panel.
   - Enter a comment: "Verified that switch port mode trunk is missing."
   - Click **✅ ACCEPT Diagnosis**.
   - Review confirmation success banner.

---

## Scenario B: Testing AI Blindspot & Human Correction (RAI_01)

1. **Preload Blindspot Case**:
   - Go to `🛡 Responsible AI` page.
   - Scroll down to **RAI_01** (AI claims ACL issue, but actually a routing issue).
   - Click **Load blindspot case RAI_01**.
2. **Execute Diagnosis**:
   - In the `🔍 Diagnose Case` workspace, click **🔍 Diagnose Network Connection**.
3. **Examine Mismatch**:
   - The AI output indicates an **ACL issue** (which is incorrect).
   - The **Deterministic Rule Checker** reports **Missing Route** as **FAIL** because route to 192.168.5.0/24 is missing from `show ip route`.
   - Observe the prominent yellow banner: **⚠️ Diagnosis Disagreement Detected between AI and Deterministic Rules!**
4. **Correct the Diagnosis**:
   - Scroll to the Review Panel.
   - Enter a comment: "Overriding AI diagnosis. The routing table is missing route to 192.168.5.0/24. The ACL has 0 deny matches."
   - Click the **✏️ EDIT & APPROVE** popover.
   - In the "Corrected Root Cause" field, type: `Missing static route to destination subnet 192.168.5.0/24 on Core Router.`
   - Click **Submit Corrected Diagnosis**.
5. **Verify Logs & Dashboard**:
   - Navigate to `🧑💻 Human Review` to confirm the edit decision is stored.
   - Check `📊 Analytics` to see the updated AI Agreement rate chart.
