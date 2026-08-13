# Responsible AI & Human Oversight Framework

Integrating artificial intelligence into IT infrastructure diagnostics presents risks that must be managed. NetSage AI incorporates specific guardrails to maintain safety and auditability.

---

## 1. Why AI Models Make Mistakes
Language Models reason based on semantic associations and patterns. In networking troubleshooting, they may make mistakes due to:
* **Association Distractors**: Seeing a security ACL configured might distract the model into assuming an ACL block, even if the routing table does not contain a route to the subnet.
* **Implicit Deny Bias**: Models often assume that any security policy blocks traffic by default, failing to verify the specific lines or hit counts.
* **Textual Hallucination**: AI models might invent configuration settings or assume an interface is up because it was listed in a topology diagram, ignoring actual administrative states.

## 2. Mitigation Strategy: Dual Engine
To protect against these blindspots, NetSage AI runs a hybrid verification model:
1. **Semantic Layer (LLM)**: Analyzes symptom descriptions, topology summaries, and parses command outputs for high-level patterns.
2. **Logical Layer (Python)**: Executes deterministic rules on parsed output variables. Since this code runs exact mathematical logic (e.g. evaluating if an IP address belongs to an IP network using `ipaddress`), it is immune to hallucination.

When these two sources conflict, the system displays a mismatch warning to halt automated operations.

## 3. Human-in-the-Loop Safeguards
Under no circumstances should the system make autonomous configuration changes to devices. All generated solutions are strictly advisory:
* The system lists CLI commands in fix steps for administrative review.
* The system forces the administrator to manually select **ACCEPT**, **EDIT**, or **REJECT** before recording the final diagnostic state.
* The correction registry (`responsible_ai_log.csv`) acts as a paper trail, ensuring accountability.
