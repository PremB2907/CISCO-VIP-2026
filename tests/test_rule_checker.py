import pytest
from engine.rule_checker import run_rule_checks

def test_duplicate_ip_detection():
    # Setup log with duplicate IPs in show ip interface brief
    log = (
        "Router# show ip interface brief\n"
        "GigabitEthernet0/0     192.168.1.1     YES manual up                    up\n"
        "GigabitEthernet0/1     192.168.1.1     YES manual up                    up\n"
    )
    res = run_rule_checks("Symptom", "Topology", log)
    dup_rule = next(r for r in res["rule_checks"] if r["rule"] == "duplicate_ip")
    assert dup_rule["status"] == "FAIL"
    assert "configured on multiple interfaces" in dup_rule["evidence"]

def test_gateway_mismatch():
    # Host IP 192.168.1.50/24 with default gateway 192.168.2.1
    topology = "PC IP: 192.168.1.50, Subnet: 255.255.255.0, Gateway: 192.168.2.1"
    log = "PC> ipconfig\nIP Address. . . . : 192.168.1.50\nSubnet Mask . . . : 255.255.255.0\nDefault Gateway . : 192.168.2.1"
    res = run_rule_checks("Cannot reach internet", topology, log)
    gw_rule = next(r for r in res["rule_checks"] if r["rule"] == "gateway_mismatch")
    assert gw_rule["status"] == "FAIL"
    assert "outside host subnet" in gw_rule["evidence"]

def test_interface_down():
    # Interface administratively down
    log = (
        "Switch# show ip interface brief\n"
        "FastEthernet0/1       192.168.1.5     YES manual administratively down down\n"
    )
    res = run_rule_checks("Port is down", "Topology", log)
    intf_rule = next(r for r in res["rule_checks"] if r["rule"] == "interface_down")
    assert intf_rule["status"] == "FAIL"
    assert "administratively shut down" in intf_rule["evidence"]

def test_missing_vlan():
    # Config has access vlan 50, but show vlan brief only has vlan 10, 20
    log = (
        "Switch# show running-config\n"
        "interface FastEthernet0/1\n"
        " switchport access vlan 50\n"
        "Switch# show vlan brief\n"
        "10   Finance                          active    Fa0/2\n"
        "20   Sales                            active    Fa0/3\n"
    )
    res = run_rule_checks("Port is inactive", "Topology", log)
    vlan_rule = next(r for r in res["rule_checks"] if r["rule"] == "missing_vlan")
    assert vlan_rule["status"] == "FAIL"
    assert "VLAN 50" in vlan_rule["evidence"]

def test_missing_route():
    # Destination IP is 10.10.10.100, but route only has 192.168.1.0/24
    symptom = "Cannot ping Headquarters Server 10.10.10.100"
    log = (
        "Router# show ip route\n"
        "Gateway of last resort is not set\n"
        "C    192.168.1.0/24 is directly connected, GigabitEthernet0/0\n"
    )
    res = run_rule_checks(symptom, "Topology", log)
    route_rule = next(r for r in res["rule_checks"] if r["rule"] == "missing_route")
    assert route_rule["status"] == "FAIL"
    assert "No routing entry or default route" in route_rule["evidence"]

def test_wrong_subnet_mask():
    # Host IP has 255.255.255.0, but router gateway interface has 255.255.255.240
    log = (
        "PC> ipconfig\n"
        "IP Address. . . . : 192.168.1.15\n"
        "Subnet Mask . . . : 255.255.255.0\n"
        "Default Gateway . : 192.168.1.1\n\n"
        "Router# show ip interface brief\n"
        "GigabitEthernet0/0     192.168.1.1     YES manual up                    up\n\n"
        "Router# show running-config\n"
        "interface GigabitEthernet0/0\n"
        " ip address 192.168.1.1 255.255.255.240"
    )
    res = run_rule_checks("Host cannot ping gateway", "Topology", log)
    mask_rule = next(r for r in res["rule_checks"] if r["rule"] == "wrong_subnet_mask")
    assert mask_rule["status"] == "FAIL"
    assert "uses mask 255.255.255.0" in mask_rule["evidence"]
