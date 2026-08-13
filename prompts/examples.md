# Worked Diagnosis Examples

Below are reference examples showing the expected raw JSON responses for specific troubleshooting inputs.

---

## Example 1: Access Port in Wrong VLAN

### Symptom:
PC-A in the Finance department cannot reach the Finance Server. Other PCs in the same physical room can reach their servers, but they are in the Sales department.

### Topology Notes:
PC-A (192.168.10.15/24) is connected to switch port Fa0/5. The Finance Server is on VLAN 10 (192.168.10.100/24). Sales is on VLAN 20.

### Cisco Show Command Outputs:
```text
Switch# show vlan brief
VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Fa0/1, Fa0/2, Fa0/3, Fa0/4
10   Finance                          active    Fa0/6, Fa0/7, Fa0/8
20   Sales                            active    Fa0/5, Fa0/9, Fa0/10
99   Management                       active
```

### Expected Output JSON:
```json
{
  "root_cause": "Switch port Fa0/5 is assigned to VLAN 20 (Sales) instead of VLAN 10 (Finance).",
  "osi_layer": "Layer 2",
  "confidence": 0.95,
  "severity": "Medium",
  "evidence": [
    "Switch port Fa0/5 is active and assigned to VLAN 20",
    "Finance department is designated as VLAN 10",
    "VLAN 10 is active but only contains ports Fa0/6, Fa0/7, and Fa0/8"
  ],
  "next_command": "show interfaces Fa0/5 switchport",
  "fix_steps": [
    "Enter configuration mode on the switch.",
    "Navigate to interface FastEthernet0/5: interface Fa0/5",
    "Assign interface to VLAN 10: switchport access vlan 10",
    "Verify the assignment by running: show vlan brief"
  ],
  "alternative_causes": [
    "Incorrect IP address or subnet mask configured on PC-A",
    "Physical cabling issue on port Fa0/5"
  ],
  "reasoning_summary": "The switchport Fa0/5 is mapped to the Sales VLAN (VLAN 20), whereas the Finance department and Finance Server reside in VLAN 10. PC-A's physical port must be reassigned to the correct VLAN."
}
```

---

## Example 2: Missing Static Route to Remote Network

### Symptom:
Branch PC (192.168.20.10) cannot communicate with Headquarters Server (10.10.10.100). The Branch router can reach Headquarters, but returns 'U.U.U' when pinging the Server.

### Topology Notes:
Branch Router is Router-1 (WAN 172.16.1.1). HQ Router is Router-2 (WAN 172.16.1.2). Router-1 has LAN 192.168.20.0/24. Router-2 has LAN 10.10.10.0/24. Router-1 routing table lacks 10.10.10.0/24.

### Cisco Show Command Outputs:
```text
Router-1# show ip route
Gateway of last resort is not set

      172.16.0.0/16 is subnetted, 1 subnets
C        172.16.1.0 is directly connected, Serial0/1/0
      192.168.20.0/24 is subnetted, 1 subnets
C        192.168.20.0 is directly connected, GigabitEthernet0/0
```

### Expected Output JSON:
```json
{
  "root_cause": "Router-1 has no static route or default route to reach the Headquarters subnet 10.10.10.0/24.",
  "osi_layer": "Layer 3",
  "confidence": 0.98,
  "severity": "High",
  "evidence": [
    "Router-1 routing table only contains entries for directly connected subnets 172.16.1.0/24 and 192.168.20.0/24",
    "Route to Headquarters subnet 10.10.10.0/24 is missing from Router-1's routing table",
    "Gateway of last resort is not set on Router-1"
  ],
  "next_command": "show ip route",
  "fix_steps": [
    "Log into Router-1 CLI.",
    "Enter global configuration mode: configure terminal",
    "Configure a static route to the remote subnet pointing to the next-hop IP of Router-2: ip route 10.10.10.0 255.255.255.0 172.16.1.2",
    "Verify the route is present: show ip route"
  ],
  "alternative_causes": [
    "OSPF or other dynamic routing protocol is disabled on Router-1 or Router-2",
    "HQ Router (Router-2) is missing a return route to Branch LAN subnet 192.168.20.0/24"
  ],
  "reasoning_summary": "Router-1 cannot forward packets destined for 10.10.10.100 because it lacks a default route or a specific routing path to the 10.10.10.0/24 subnet. Adding a static route to Router-2's WAN IP solves this."
}
```
