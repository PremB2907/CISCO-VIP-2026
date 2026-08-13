from pydantic import BaseModel, Field, field_validator
from typing import List

class DiagnosisSchema(BaseModel):
    root_cause: str = Field(..., description="Likely network configuration error or issue description.")
    osi_layer: str = Field(..., description="OSI Layer where the problem lies, e.g. Layer 1, Layer 2, Layer 3, Layer 4, Layer 7")
    confidence: float = Field(..., description="Confidence score from 0.0 to 1.0.")
    severity: str = Field(..., description="Severity level, e.g., Low, Medium, High.")
    evidence: List[str] = Field(..., description="Extracts or findings from the output supporting the cause.")
    next_command: str = Field(..., description="Recommended Cisco CLI troubleshooting command.")
    fix_steps: List[str] = Field(..., description="Recommended steps to fix the issue.")
    alternative_causes: List[str] = Field(default_factory=list, description="Plausible alternatives if confidence is low.")
    reasoning_summary: str = Field(..., description="A short narrative summarizing the diagnostic path.")

    @field_validator("confidence")
    @classmethod
    def check_confidence_range(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return v

    @field_validator("osi_layer")
    @classmethod
    def validate_osi_layer(cls, v: str) -> str:
        valid_layers = ["Layer 1", "Layer 2", "Layer 3", "Layer 4", "Layer 5", "Layer 6", "Layer 7"]
        cleaned = v.strip().title()
        # Handle cases where LLM returns just '3' or 'Layer3'
        if cleaned in ["1", "2", "3", "4", "5", "6", "7"]:
            return f"Layer {cleaned}"
        if cleaned.replace(" ", "") in [l.replace(" ", "") for l in valid_layers]:
            # Normalise spacing
            for val in valid_layers:
                if cleaned.replace(" ", "") == val.replace(" ", ""):
                    return val
        raise ValueError(f"OSI layer '{v}' is invalid. Must be one of: {', '.join(valid_layers)}")
