import pytest
import pandas as pd
import os

def test_cases_dataset_integrity():
    csv_file = "data/cases.csv"
    assert os.path.exists(csv_file) is True
    
    df = pd.read_csv(csv_file)
    assert len(df) >= 30
    
    # Required columns
    required_cols = [
        "case_id", "title", "category", "symptom", "topology_note",
        "show_outputs", "expected_fault", "expected_osi_layer",
        "concept_tag", "severity", "expected_next_command", "expected_fix"
    ]
    for col in required_cols:
        assert col in df.columns
        
    # Check that we have at least 1 case in each required category
    categories = df["category"].unique()
    expected_categories = ["VLAN", "Gateway/IP", "DHCP", "DNS", "Static Routing", "Inter-VLAN Routing", "ACL", "NAT", "Wireless"]
    for cat in expected_categories:
        assert cat in categories
        
    # Check that all case_ids are unique
    assert df["case_id"].is_unique is True
