# NetSage Network Diagnosis Request

You are provided with network troubleshooting data from a Cisco Packet Tracer laboratory scenario.
Analyze the following inputs carefully:

### 1. Troubleshooting Symptom
{symptom}

### 2. Topology Notes
{topology_note}

### 3. Cisco `show` Command Outputs
```text
{show_outputs}
```

### 4. Optional Configurations / Additional Info
```text
{optional_config}
```

---

## Instructions

Analyze the outputs and identify the configuration error or fault.
Generate a response in **strict JSON format**. The JSON must follow the schema below exactly:

```json
{{
  "root_cause": "A concise description of the main network fault/error",
  "osi_layer": "The main OSI layer where the fault lies (e.g., 'Layer 1', 'Layer 2', 'Layer 3', 'Layer 4', 'Layer 7')",
  "confidence": 0.85, 
  "severity": "Low/Medium/High",
  "evidence": [
    "Specific line or fact extracted from the show outputs supporting this finding",
    "Another supporting fact"
  ],
  "next_command": "The single most useful Cisco show or debug command to run next (e.g. 'show ip route')",
  "fix_steps": [
    "Step-by-step description of how to resolve the issue manually. Include Cisco CLI commands where applicable."
  ],
  "alternative_causes": [
    "Plausible alternative explanations if confidence is not 100%"
  ],
  "reasoning_summary": "A concise, logical walkthrough of how the evidence leads to the diagnosed root cause."
}}
```

### Important Quality Guidelines:
1. **No Hallucination**: Quote actual text or stats from the `show_outputs` or `topology_note` in your `"evidence"` list. Do not make up configurations or command results that are not in the input.
2. **Insufficient Evidence**: If the evidence is insufficient to identify the root cause confidently, do not invent reasons. Lower the `"confidence"` score (e.g., below 0.5) and specify the most useful `"next_command"` to gather more data.
3. **No Code Block Wrappers**: Return ONLY raw JSON text. Do not wrap the JSON in ```json ... ``` code blocks in your API response.
4. **Confidence Scale**: The `"confidence"` must be a float between `0.0` and `1.0`.
5. **No Network Modifications**: All fix steps must be manual instructions. Do not write scripts or pretend to execute them.
