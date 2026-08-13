# NetSage AI: User Interface Layout

This file documents the layout structure of the Streamlit application for grading reference.

---

## 1. Sidebar Navigation
* Dark tech styling with radio options:
  1. `🏠 Overview` (Summary and Demo Launch)
  2. `🔍 Diagnose Case` (Active diagnostic workspace)
  3. `📂 Case Library` (List of 44 troubleshooting scenarios)
  4. `🧑💻 Human Review` (Audit trail log registry)
  5. `📊 Analytics` (Plotly distribution and agreement charts)
  6. `🛡 Responsible AI` (Discussion on safety and blindspots)
  7. `ℹ About` (Internship project information)

## 2. Overview Dashboard KPI Cards
* Five colored border boxes on top:
  * **Total Cases**: 44
  * **Categories**: 9
  * **AI Agreement Rate**: Dynamic % calculated from logged review entries
  * **Human Corrections**: Sum of edited and rejected reviews
  * **High Severity**: Number of high priority cases in the library

## 3. Diagnose Page Interface
* Large text area fields for Symptoms, Topology, and CLI Command logs.
* Primary colored buttons for running diagnoses.
* Side-by-side display columns comparing LLM Output and Rule Checker logs.
* Disagreement warning banner when conflict logic triggers.
* Review panels with three interactive options (Accept, Edit & Approve popover, Reject).
