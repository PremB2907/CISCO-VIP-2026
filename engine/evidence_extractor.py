import re
import ipaddress
from typing import Dict, List, Any, Optional

def extract_ipconfig_pcs(text: str) -> List[Dict[str, Any]]:
    """
    Extracts PC IP configurations from text (like 'ipconfig' output).
    Format returned: [{'ip': '192.168.1.50', 'mask': '255.255.255.0', 'gateway': '192.168.1.254', 'dns': [...]}]
    """
    pcs = []
    # Split text by PC section indicator if there are multiple, e.g. PC-1>, PC-A>
    sections = re.split(r'(?:PC-\w+|PC\d+|Host\d+)>', text)
    
    # If no split occurred, analyze the whole text
    blocks = sections if len(sections) > 1 else [text]
    
    for block in blocks:
        ip_match = re.search(r'IP\s+Address[ .:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', block, re.IGNORECASE)
        mask_match = re.search(r'Subnet\s+Mask[ .:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', block, re.IGNORECASE)
        gw_match = re.search(r'Default\s+Gateway[ .:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', block, re.IGNORECASE)
        dns_matches = re.findall(r'DNS\s+Servers?[ .:]+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', block, re.IGNORECASE)
        
        if ip_match:
            pcs.append({
                "ip": ip_match.group(1),
                "mask": mask_match.group(1) if mask_match else "255.255.255.0",
                "gateway": gw_match.group(1) if gw_match else "0.0.0.0",
                "dns": dns_matches
            })
    return pcs

def extract_interfaces_brief(text: str) -> List[Dict[str, Any]]:
    """
    Parses 'show ip interface brief' outputs.
    Format returned: [{'interface': 'GigabitEthernet0/0', 'ip': '192.168.1.1', 'status': 'up', 'protocol': 'up'}]
    """
    interfaces = []
    # Matches: Interface IP-Address OK? Method Status Protocol
    # e.g.: GigabitEthernet0/0     192.168.1.1     YES manual up                    up
    # e.g.: FastEthernet0/10       unassigned      YES unset  administratively down down
    lines = text.splitlines()
    for line in lines:
        match = re.match(
            r'^\s*([A-Za-z0-9/\.\-]+)\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|unassigned)\s+(?:YES|NO)\s+(?:manual|unset|DHCP|NVRAM|other)\s+(up|down|administratively down)\s+(up|down)\s*$',
            line.strip(),
            re.IGNORECASE
        )
        if match:
            interfaces.append({
                "interface": match.group(1),
                "ip": match.group(2),
                "status": match.group(3).lower(),
                "protocol": match.group(4).lower()
            })
    return interfaces

def extract_vlans(text: str) -> Dict[int, Dict[str, Any]]:
    """
    Parses 'show vlan brief' outputs.
    Format returned: {10: {'name': 'Finance', 'status': 'active', 'ports': ['Fa0/6', 'Fa0/7']}}
    """
    vlans = {}
    lines = text.splitlines()
    for line in lines:
        # Match standard rows like:
        # 10   Finance                          active    Fa0/6, Fa0/7, Fa0/8
        # or 20   Sales                            active
        match = re.match(r'^(\d+)\s+([A-Za-z0-9\-_]+)\s+(active|suspended)\s*(.*)$', line.strip())
        if match:
            vlan_id = int(match.group(1))
            ports_raw = match.group(4).strip()
            # Split ports by comma and clean
            ports = [p.strip() for p in ports_raw.split(',') if p.strip()] if ports_raw else []
            vlans[vlan_id] = {
                "name": match.group(2),
                "status": match.group(3),
                "ports": ports
            }
    return vlans

def extract_trunks(text: str) -> List[Dict[str, Any]]:
    """
    Parses 'show interfaces trunk' outputs.
    Format returned: [{'interface': 'Gi0/1', 'mode': 'on', 'native_vlan': 1, 'allowed_vlans': [1, 20, 99]}]
    """
    trunks = []
    lines = text.splitlines()
    
    # Track which section we are in (e.g. Mode/Native vs Allowed)
    current_section = None
    
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        
        # Identify section headers
        if "Vlans allowed on trunk" in line:
            current_section = "allowed"
            continue
        if "Port" in line and "Native vlan" in line:
            current_section = "status"
            continue
            
        # Parse status table
        # Gi0/1       on           802.1q         trunking      1
        if current_section == "status":
            match = re.match(r'^([A-Za-z0-9/\-]+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\d+)', line_clean)
            if match:
                trunks.append({
                    "interface": match.group(1),
                    "mode": match.group(2),
                    "encapsulation": match.group(3),
                    "status": match.group(4),
                    "native_vlan": int(match.group(5)),
                    "allowed_vlans": []
                })
        
        # Parse allowed table
        # Gi0/1       1,20,99
        # or Gi0/1       1-10,20
        elif current_section == "allowed":
            match = re.match(r'^([A-Za-z0-9/\-]+)\s+(\d+[\d,\-]*|all|none)', line_clean)
            if match:
                port = match.group(1)
                vlans_str = match.group(2)
                allowed_list = []
                
                if vlans_str == "all":
                    allowed_list = list(range(1, 4095))
                elif vlans_str != "none":
                    # Parse range format like 1,20,30-35
                    parts = vlans_str.split(',')
                    for part in parts:
                        if '-' in part:
                            start, end = part.split('-')
                            allowed_list.extend(range(int(start), int(end) + 1))
                        else:
                            allowed_list.append(int(part))
                
                # Update existing status entry
                for trunk in trunks:
                    if trunk["interface"] == port:
                        trunk["allowed_vlans"] = allowed_list
                        break
                else:
                    # If allowed table lists it but status doesn't (rare)
                    trunks.append({
                        "interface": port,
                        "mode": "unknown",
                        "encapsulation": "unknown",
                        "status": "unknown",
                        "native_vlan": 1,
                        "allowed_vlans": allowed_list
                    })
    return trunks

def extract_dhcp_pools(text: str) -> List[Dict[str, Any]]:
    """
    Parses DHCP configurations from 'show running-config'.
    Format returned: [{'name': 'LOCAL_POOL', 'network': '192.168.1.0/24', 'gateway': '192.168.1.1', 'dns': '8.8.8.8'}]
    """
    pools = []
    # Split text by 'ip dhcp pool'
    sections = re.split(r'ip dhcp pool\s+', text)
    if len(sections) > 1:
        for section in sections[1:]:
            lines = section.splitlines()
            pool_name = lines[0].strip()
            
            network = None
            gateway = None
            dns = None
            
            for line in lines[1:]:
                # Check end of section
                if line.startswith('!') or line.startswith('ip dhcp') or (line and not line.startswith(' ')):
                    break
                
                # Match network: network 192.168.1.0 255.255.255.0 or network 192.168.1.0 /24
                net_match = re.search(r'network\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|/\d+)', line, re.IGNORECASE)
                if net_match:
                    ip = net_match.group(1)
                    mask_or_prefix = net_match.group(2)
                    if mask_or_prefix.startswith('/'):
                        network = f"{ip}{mask_or_prefix}"
                    else:
                        network = f"{ip}/{mask_or_prefix}"
                
                # Match default-router
                gw_match = re.search(r'default-router\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', line, re.IGNORECASE)
                if gw_match:
                    gateway = gw_match.group(1)
                    
                # Match dns-server
                dns_match = re.search(r'dns-server\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', line, re.IGNORECASE)
                if dns_match:
                    dns = dns_match.group(1)
                    
            pools.append({
                "name": pool_name,
                "network": network,
                "gateway": gateway,
                "dns": dns
            })
    return pools

def extract_routes(text: str) -> List[Dict[str, Any]]:
    """
    Parses routing tables from 'show ip route'.
    Format returned: [{'type': 'S', 'subnet': '10.10.10.0/24', 'next_hop': '172.16.1.2', 'interface': 'Serial0/1/0'}]
    """
    routes = []
    lines = text.splitlines()
    for line in lines:
        line_clean = line.strip()
        
        # Match standard IOS static or connected routes
        # e.g.: S    10.10.10.0/24 [1/0] via 172.16.1.2
        # e.g.: C    192.168.1.0/24 is directly connected, GigabitEthernet0/0
        # e.g.: S*   0.0.0.0/0 [1/0] via 203.0.113.1
        
        # Dynamic static route: S* 0.0.0.0/0 via 203.0.113.1
        static_match = re.match(r'^(S\*?)\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d+)\s+\[\d+/\d+\]\s+via\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', line_clean)
        if static_match:
            routes.append({
                "type": "S",
                "subnet": static_match.group(2),
                "next_hop": static_match.group(3),
                "interface": None
            })
            continue
            
        connected_match = re.match(r'^(C)\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d+)\s+is directly connected,\s+(\S+)', line_clean)
        if connected_match:
            routes.append({
                "type": "C",
                "subnet": connected_match.group(2),
                "next_hop": None,
                "interface": connected_match.group(3).rstrip(',')
            })
            continue

        # Alternative static route with exit interface
        # e.g.: S    192.168.50.0/24 [1/0] via Serial0/1/0
        exit_match = re.match(r'^(S\*?)\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d+)\s+\[\d+/\d+\]\s+via\s+(\S+)', line_clean)
        if exit_match:
            routes.append({
                "type": "S",
                "subnet": exit_match.group(2),
                "next_hop": None,
                "interface": exit_match.group(3)
            })
            continue
            
    return routes

def extract_helper_addresses(text: str) -> List[Dict[str, Any]]:
    """
    Extracts 'ip helper-address' configurations from 'show running-config'.
    Returns: [{'interface': 'GigabitEthernet0/0.10', 'helper_address': '192.168.50.5'}]
    """
    helpers = []
    sections = re.split(r'interface\s+', text)
    if len(sections) > 1:
        for section in sections[1:]:
            lines = section.splitlines()
            if not lines:
                continue
            intf_name = lines[0].strip()
            
            for line in lines[1:]:
                if line.startswith('!') or line.startswith('interface') or (line and not line.startswith(' ')):
                    break
                match = re.search(r'ip helper-address\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', line, re.IGNORECASE)
                if match:
                    helpers.append({
                        "interface": intf_name,
                        "helper_address": match.group(1)
                    })
    return helpers

def extract_nat_interfaces(text: str) -> Dict[str, str]:
    """
    Extracts ip nat inside/outside designations on interfaces.
    Returns: {'GigabitEthernet0/0': 'inside', 'Serial0/1/0': 'outside'}
    """
    nat_designations = {}
    sections = re.split(r'interface\s+', text)
    if len(sections) > 1:
        for section in sections[1:]:
            lines = section.splitlines()
            if not lines:
                continue
            intf_name = lines[0].strip()
            
            for line in lines[1:]:
                if line.startswith('!') or line.startswith('interface') or (line and not line.startswith(' ')):
                    break
                if "ip nat inside" in line:
                    nat_designations[intf_name] = "inside"
                elif "ip nat outside" in line:
                    nat_designations[intf_name] = "outside"
    return nat_designations

def extract_access_lists(text: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Parses 'show access-lists' or section from configuration.
    Returns: {'SECURE_ACL': [{'line': 10, 'action': 'permit', 'protocol': 'tcp', 'source': 'any', 'dest': 'any', 'matches': 0}]}
    """
    acls = {}
    lines = text.splitlines()
    current_acl = None
    
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
            
        # Match ACL headers:
        # Extended IP access list SECURE_ACL
        # Standard IP access list 10
        header_match = re.match(r'^(Extended|Standard)\s+IP\s+access\s+list\s+(\S+)', line_clean, re.IGNORECASE)
        if header_match:
            current_acl = header_match.group(2)
            acls[current_acl] = []
            continue
            
        # Match ACL lines:
        #     10 permit tcp any any eq 80
        #     20 deny ip any any (145 matches)
        if current_acl:
            line_match = re.match(r'^(\d+)\s+(permit|deny)\s+([a-z0-9]+)\s+(.+?)(?:\s+\((\d+)\s+matches\))?$', line_clean, re.IGNORECASE)
            if line_match:
                matches_count = int(line_match.group(5)) if line_match.group(5) else 0
                acls[current_acl].append({
                    "line_number": int(line_match.group(1)),
                    "action": line_match.group(2).lower(),
                    "protocol": line_match.group(3).lower(),
                    "rule": line_match.group(4).strip(),
                    "matches": matches_count
                })
    return acls
