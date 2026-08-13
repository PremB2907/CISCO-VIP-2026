import pytest
import json
from engine.validator import validate_ai_response

def test_valid_json_response():
    raw = """
    {
      "root_cause": "Missing route to destination network",
      "osi_layer": "Layer 3",
      "confidence": 0.86,
      "severity": "High",
      "evidence": ["Routing table lacks network"],
      "next_command": "show ip route",
      "fix_steps": ["Add static route"],
      "alternative_causes": ["ACL block"],
      "reasoning_summary": "No route exists."
    }
    """
    valid, data, err = validate_ai_response(raw)
    assert valid is True
    assert data.root_cause == "Missing route to destination network"
    assert data.confidence == 0.86
    assert data.osi_layer == "Layer 3"

def test_invalid_json_format():
    raw = "{ malformed json: true "
    valid, data, err = validate_ai_response(raw)
    assert valid is False
    assert "Malformed JSON" in err

def test_confidence_out_of_bounds():
    raw = """
    {
      "root_cause": "Missing route",
      "osi_layer": "Layer 3",
      "confidence": 1.5,
      "severity": "High",
      "evidence": ["Routing table lacks network"],
      "next_command": "show ip route",
      "fix_steps": ["Add static route"],
      "alternative_causes": [],
      "reasoning_summary": "No route exists."
    }
    """
    valid, data, err = validate_ai_response(raw)
    assert valid is False
    assert "Confidence must be between 0.0 and 1.0" in err

def test_missing_required_fields():
    raw = """
    {
      "root_cause": "Missing route",
      "osi_layer": "Layer 3",
      "confidence": 0.8
    }
    """
    valid, data, err = validate_ai_response(raw)
    assert valid is False
    assert "Validation failed" in err
    assert "Field 'severity': Field required" in err

def test_unsupported_osi_layer():
    raw = """
    {
      "root_cause": "Missing route",
      "osi_layer": "Layer 10",
      "confidence": 0.8,
      "severity": "High",
      "evidence": ["Routing table lacks network"],
      "next_command": "show ip route",
      "fix_steps": ["Add static route"],
      "alternative_causes": [],
      "reasoning_summary": "No route exists."
    }
    """
    valid, data, err = validate_ai_response(raw)
    assert valid is False
    assert "OSI layer 'Layer 10' is invalid" in err
