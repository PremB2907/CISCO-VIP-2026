# NetSage AI

### AI-Assisted Cisco Network Troubleshooting with Human Review

NetSage AI is an advanced educational helper application built for Cisco Packet Tracer networking lab environments. It integrates a Large Language Model (LLM) diagnosis pipeline with a deterministic Python-based rule verification engine and a Human-in-the-Loop review system to ensure accurate, safe, and audited network diagnostics.

---

## Overview

Junior network engineers often struggle to diagnose network failures from symptom descriptions and terminal outputs. When a host is unable to reach a server, they might struggle to isolate whether the issue is a Layer 2 VLAN configuration mismatch, a Layer 3 routing configuration error, a DHCP lease scope exhaustion, or a Layer 4 access control block. 

NetSage AI offers a structured workspace where administrators can input symptoms, topology notes, and Cisco command outputs (e.g. `show ip route`, `show ip interface brief`, `show running-config`) to receive evidence-based diagnosis, identify the relevant OSI Layer, suggest corrective CLI configuration actions, and register human audit approvals.

---

## Problem Statement

Create a troubleshooting assistant that accepts symptoms, topology notes, and command outputs, parses them, runs diagnostic checks, displays mismatches between AI and rule checker engines, and requires a human reviewer to approve (Accept), edit, or reject the AI diagnosis before it is resolved, logging all decisions to a responsible AI corrections registry.

---

## Features

* **Dual-Engine Pipeline**: Combines semantic analysis from Large Language Models with precise, logic-bound checks from a Python rule engine.
* **44 Pre-Built Packet Tracer Cases**: Realistic educational lab scenarios covering VLAN, IP Routing, Gateway/IP configurations, DHCP, DNS, ACL filters, NAT, and Wireless.
* **Dynamic Mismatch Warnings**: Highlights disagreements when the deterministic checker detects configuration issues that the AI missed.
* **Human-in-the-Loop Safeguard**: Require human approval before any case is finalized, recording whether the reviewer Accepted, Edited, or Rejected the diagnosis.
* **Responsible AI Corrections Audit**: Preloaded with 5 AI blindspot cases to test corrections logging and human-led edits.
* **Plotly Analytics Dashboard**: Visualizes agreement rates, severity distributions, OSI layer allocations, and rule failures.
* **Offline Mock Mode**: Allows full local demonstration without requiring a paid OpenAI API key.

---

## Architecture

The system uses a hybrid model merging linguistic reasoning with rule-based absolute checks:

```
[Symptom & CLI Logs]
        │
        ├───► [AI Diagnosis Engine (OpenAI API / Mock LLM)] ───┐
        │                                                      ▼
        └───► [Deterministic Rule Checker (Python Logic)] ───► [Disagreement Logic]
                                                                     │
                                                                     ▼
                                                             [Human-in-the-Loop]
                                                              (Accept/Edit/Reject)
                                                                     │
                                                                     ▼
                                                             [Responsible AI Log]
                                                                     │
                                                                     ▼
                                                             [Plotly Dashboard]
```

---

## Tech Stack

* **Backend & UI**: Python 3.11+, Streamlit
* **Data Visualizations**: Plotly
* **Data Management**: Pandas, CSV
* **AI Connector**: OpenAI SDK (compatible with any OpenAI-like API host)
* **Testing**: Pytest

---

## Project Structure

```text
NetSage-AI/
│
├── app.py                     # Main Streamlit application entrypoint
├── requirements.txt           # Library dependencies
├── README.md                  # System user manual
├── .env.example               # Config environment template
├── .gitignore                 # Files to exclude from Git
│
├── data/
│   ├── cases.csv              # 44 preloaded troubleshooting cases
│   ├── responsible_ai_log.csv # Registry storing human corrections
│   └── diagnosis_history.csv  # Run history log database
│
├── prompts/
│   ├── system_prompt.md       # Role definitions for the AI engine
│   ├── diagnose_prompt.md     # Prompt layout enforcing schema rules
│   └── examples.md            # Worked JSON examples for few-shot learning
│
├── engine/
│   ├── __init__.py
│   ├── ai_diagnoser.py        # OpenAI API client and Mock fallback
│   ├── rule_checker.py        # The 8 deterministic configuration rules
│   ├── evidence_extractor.py  # Regex parsing helper for Cisco command logs
│   ├── validator.py           # Validates JSON structure & confidence ranges
│   └── diagnosis_schema.py    # Pydantic schemas for the AI response
│
├── dashboard/
│   ├── __init__.py
│   └── analytics.py           # Plotly layout and metrics aggregation
│
├── ui/
│   ├── __init__.py
│   ├── diagnosis_view.py      # Core workspace layout
│   ├── review_view.py         # Human registry viewer layout
│   └── case_view.py           # Case library table browser
│
├── tests/
│   ├── test_rule_checker.py   # Tests for 8 deterministic rules
│   ├── test_validator.py      # Tests for validation failure states
│   └── test_cases.py          # Integrity checks for the cases CSV
│
├── sample_cases/
│   ├── vlan_issue.txt         # Port in wrong VLAN logs
│   ├── routing_issue.txt      # Missing route logs
│   ├── dhcp_issue.txt         # Missing helper address logs
│   ├── acl_issue.txt          # ACL blocking web logs
│   └── nat_issue.txt          # Swapped NAT interfaces logs
│
└── docs/
    ├── architecture.md        # Mermaid diagrams and structural details
    ├── demo_script.md         # End-to-end verification checklist
    ├── responsible_ai.md      # Discussion on safety, audit, and blindspots
    └── screenshots.md         # Application interface maps
```

---

## Installation

Ensure Python 3.11+ is installed. Follow these commands:

1. **Clone or locate workspace folder**
2. **Create a virtual environment**:
   ```bash
   python3 -m venv .venv
   ```
3. **Activate the virtual environment**:
   * **Linux / macOS**:
     ```bash
     source .venv/bin/activate
     ```
   * **Windows**:
     ```cmd
     .venv\Scripts\activate
     ```
4. **Install library dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## Environment Variables

Copy the environment example template to establish configuration settings:

```bash
cp .env.example .env
```

Open `.env` in a text editor:
* **To run with real OpenAI APIs**: Fill in `OPENAI_API_KEY=your-api-key-here`. Optionally adjust `OPENAI_MODEL` and `OPENAI_API_BASE`.
* **To run offline (Mock Mode)**: Leave `OPENAI_API_KEY` blank or set `NETSAGE_MODE=mock`. The app will function locally using mock data.

---

## Running the Application

Execute the Streamlit application from the root directory:

```bash
streamlit run app.py
```

Open the local URL displayed (normally `http://localhost:8501`) in a web browser.

---

## Dataset

The `data/cases.csv` database contains **44 realistic Packet Tracer troubleshooting cases** covering:
* **VLAN** (5 cases): Wrong port membership, deleted VLANs, allowed trunk mismatches.
* **Gateway/IP** (4 cases): Incorrect host gateway IP, duplicate IP conflict, default gateway outside subnet, router interface shutdown.
* **DHCP** (5 cases): Missing DHCP relay helpers, missing pool default router, IP address pool scope exhaustion.
* **DNS** (4 cases): Misconfigured client DNS IP, unreachable DNS server due to routing down, global domain lookup disabled.
* **Static Routing** (5 cases): Missing route to target remote net, next-hop IP typos, down exit interface routes.
* **Inter-VLAN Routing** (5 cases): Sub-interfaces missing dot1Q encapsulations, shut down subinterfaces, wrong subinterface subnets, switch trunk links configured as access ports.
* **ACL** (5 cases): ACL blocking TCP 80/443, ACL applied inbound instead of outbound, incorrect wildcard masks, implicit deny blocks.
* **NAT** (4 cases): Swapped inside/outside interfaces, dynamic NAT missing overload/PAT parameters, NAT ACL mismatches.
* **Wireless** (3 cases): PSK key mismatches, missing Option 43 for Lightweight AP controllers, WLC port down.
* **Responsible AI** (5 cases): Intentionally incorrect scenarios where AI makes mistakes to test human edits.

---

## AI Diagnosis Pipeline

1. **Context Construction**: Formats the system prompt, guidelines, and input values.
2. **Schema Enforcement**: Directs the LLM to output a raw JSON dictionary.
3. **Pydantic Validation**: `engine/validator.py` checks that:
   * Confidence is between `0.0` and `1.0`.
   * OSI layer format is normalized (e.g. `Layer 3`).
   * Necessary diagnostic fields exist.
4. **Fallback Handling**: If JSON parsing fails, it displays warnings without crashing the app.

---

## Rule Checker

The deterministic engine (`engine/rule_checker.py`) parses command texts for:
* **duplicate_ip**: Checks for ARP tables and duplicate IP configurations.
* **wrong_subnet_mask**: Checks for mask mismatch between client configuration and gateway subinterface commands.
* **gateway_mismatch**: Verifies gateway IP belongs inside the client subnet range.
* **interface_down**: Scans interface logs for administratively down or line protocol failures.
* **missing_vlan**: Flags ports assigned to VLANs not present in switch databases.
* **missing_route**: Confirms target IP destinations possess valid static/default routes.
* **trunk_problems**: Warns about Native VLAN mismatches or incorrect VLANAllowed lists.
* **dhcp_problems**: Checks for APIPA IPs (`169.254.x.x`), missing relays, or missing config arguments in DHCP pools.

---

## Human Review & Audit Logging

Every diagnosis must be manually audited before it can be registered:
* **ACCEPT**: Confirms agreement.
* **EDIT**: Allows the user to rewrite/correct the root cause.
* **REJECT**: Dismisses the AI diagnosis.

All decisions, comments, and timestamps are recorded in `data/responsible_ai_log.csv`.

---

## Responsible AI Scenarios

The system has **5 blindspot cases (RAI_01 - RAI_05)**. In mock mode, the AI is programmed to give incorrect diagnoses for these:
* *Example*: In **RAI_01**, the AI blames a router ACL. However, the rule checker flags **Missing Route** because the route to the target IP is missing from `show ip route`.
* The interface alerts the user to the mismatch. The user edits the root cause and logs the correct diagnosis.

---

## Performance Dashboard

The **Analytics** view aggregates history metrics:
* Shows total diagnoses run and average agreement rate.
* Renders Plotly charts tracking cases by category, severity percentages, OSI layer counts, and human decision spreads.
* Displays rule checker failure counts.

---

## Testing

Run unit and integration tests using pytest:

```bash
.venv/bin/python -m pytest tests/
```

*Expected output*: `12 passed in X seconds`

---

## Packet Tracer Demo reproducing steps

For detailed step-by-step reproduction of VLAN, Inter-VLAN routing, DHCP, ACL, and NAT cases, please consult `docs/demo_script.md` or the corresponding logs in `sample_cases/`.

---

## Example Diagnosis

Below is the expected JSON output schema format generated for a missing route:

```json
{
  "root_cause": "Missing route to destination network",
  "osi_layer": "Layer 3",
  "confidence": 0.86,
  "severity": "High",
  "evidence": [
    "The routing table does not contain the destination network",
    "The host can reach its default gateway"
  ],
  "next_command": "show ip route",
  "fix_steps": [
    "Verify the destination network",
    "Add or restore the appropriate static route: ip route 10.0.0.0 255.255.255.0 172.16.1.2"
  ],
  "alternative_causes": [
    "ACL blocking the destination",
    "Incorrect default gateway"
  ],
  "reasoning_summary": "Local gateway connectivity works, but the destination network is absent from routing information."
}
```

---

## Limitations

* **Command Scope**: The rule checker is limited to standard Cisco iOS command outputs (`show ip route`, `show ip interface brief`, `show vlan brief`, `show interfaces trunk`, `show running-config`, `show ip arp`, `show ip dhcp pool`, `show access-lists`).
* **Offline Mock Boundaries**: Dynamic custom mock responses rely on rule checker flags.

---

## Future Scope

* **Config Generation**: Automatically generate Cisco router configuration patch snippets (`.txt` files) ready to copy-paste.
* **API Multi-Provider Support**: Integrate local LLM servers (like Ollama or Llama.cpp) directly via env configurations.
* **Telnet / SSH Connectors**: Connect directly to Cisco routers/switches to fetch command outputs dynamically.

---

## Team / Internship Project

* **Student Team**: CISCO VIP 2026 Lab 2
* **Project Role**: Capstone Applied AI Network Troubleshooter Prototype.
* **Submission Date**: August 2026.
