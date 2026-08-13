# System Architecture

NetSage AI uses a dual-engine analysis pipeline designed to combine the cognitive reasoning power of Large Language Models (LLMs) with the absolute precision of a Python-based rule engine.

```mermaid
graph TD
    subgraph Input
        A[Symptom Description] --> E[Diagnostic Interface]
        B[Topology Notes] --> E
        C[Cisco CLI Logs] --> E
    end
    
    subgraph Engines
        E --> F[Deterministic Rule Checker]
        E --> G[AI Diagnosis Engine]
    end
    
    subgraph Merging
        F --> H[Disagreement Logic]
        G --> H
    end
    
    subgraph Human Review
        H --> I[Human-in-the-Loop Validation]
        I --> J{Decision}
        J -->|Accept| K[Logged to Registry]
        J -->|Edit| K
        J -->|Reject| K
    end
    
    subgraph Analytics
        K --> L[Dashboard Registry]
    end
```

## Core Components

### 1. Hybrid Diagnosis Core
* **AI Diagnosis Engine (`engine/ai_diagnoser.py`)**: Responsible for deep, semantic network reasoning. It constructs context-aware instructions leveraging the system prompts (`prompts/system_prompt.md`, `prompts/diagnose_prompt.md`) to output clean JSON matching a strict schema.
* **Deterministic Rule Checker (`engine/rule_checker.py`)**: Runs pure Python checks using parsed network parameters. It matches Cisco CLI inputs against concrete rules (e.g. gateway subnet belonging, down status, duplicate IP checks) and returns a standard success/fail schema.
* **Mismatches & Disagreement Logic**: Compares findings from both engines side-by-side. If the rule checker detects a failure (e.g., duplicate IP) but the AI points elsewhere, it raises a flag to warn the user.

### 2. Mock Fallback Provider
To support robust offline demo capabilities, the AI Engine contains a pre-built mock provider. If an OpenAI API key is missing or invalid:
1. It parses the inputs and checks if they map to the preloaded 44-case dataset (`data/cases.csv`).
2. If yes, it loads the corresponding correct response (or incorrect response for the 5 blindspot cases).
3. If no, it dynamically evaluates the rule checker outputs and constructs a mock JSON matching the detected error.

### 3. Human-in-the-Loop System
The system is built on the principle that AI output is advisory. The registry logs all reviews (Accept, Edit, Reject) into `data/responsible_ai_log.csv` alongside commentator remarks to ensure administrative traceability.
