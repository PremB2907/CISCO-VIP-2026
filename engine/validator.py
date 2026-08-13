import json
import re
from typing import Dict, Any, Tuple
from pydantic import ValidationError
from engine.diagnosis_schema import DiagnosisSchema

def clean_json_string(raw_text: str) -> str:
    """
    Cleans raw model output to extract only the JSON structure.
    Removes markdown backticks if present.
    """
    cleaned = raw_text.strip()
    
    # Try to find a JSON block wrapped in markdown ```json ... ```
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', cleaned, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Otherwise try to find the first '{' and last '}'
    first_brace = cleaned.find('{')
    last_brace = cleaned.rfind('}')
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return cleaned[first_brace:last_brace + 1].strip()
        
    return cleaned

def validate_ai_response(raw_text: str) -> Tuple[bool, Any, str]:
    """
    Validates a raw AI string response.
    Returns:
        (is_valid: bool, parsed_data_or_error_dict: DiagnosisSchema/dict, error_message: str)
    """
    if not raw_text or not raw_text.strip():
        return False, None, "The AI response is empty."

    cleaned_text = clean_json_string(raw_text)
    
    try:
        data = json.loads(cleaned_text)
    except json.JSONDecodeError as e:
        return False, None, f"Malformed JSON: {str(e)}\nRaw Response text:\n{raw_text}"

    try:
        validated_data = DiagnosisSchema(**data)
        return True, validated_data, ""
    except ValidationError as e:
        # Construct a readable error message
        errors = []
        for error in e.errors():
            loc = " -> ".join(str(x) for x in error["loc"])
            errors.append(f"Field '{loc}': {error['msg']}")
        return False, data, "Validation failed:\n" + "\n".join(errors)
