import re
import ipaddress
from typing import Dict, List, Any
from engine.evidence_extractor import (
    extract_ipconfig_pcs,
    extract_interfaces_brief,
    extract_vlans,
    extract_trunks,
    extract_dhcp_pools,
    extract_routes,
    extract_helper_addresses,
    extract_nat_interfaces,
    extract_access_lists
)

def run_rule_checks(symptom: str, topology_note: str, show_outputs: str, optional_config: str = "") -> Dict[str, List[Dict[str, Any]]]:
    """
    Executes 8 deterministic rule checks on the input texts and returns a structured list of check results.
    """
    combined_text = f"{symptom}\n{topology_note}\n{show_outputs}\n{optional_config}"
    
    results = []

    # Extract all configurations
    pcs = extract_ipconfig_pcs(combined_text)
    interfaces = extract_interfaces_brief(combined_text)
    vlans = extract_vlans(combined_text)
    trunks = extract_trunks(combined_text)
    dhcp_pools = extract_dhcp_pools(combined_text)
    routes = extract_routes(combined_text)
    helpers = extract_helper_addresses(combined_text)
    nat_interfaces = extract_nat_interfaces(combined_text)
    acls = extract_access_lists(combined_text)

    # 1. Duplicate IP Address Check
    dup_check = check_duplicate_ips(interfaces, combined_text)
    results.append(dup_check)

    # 2. Wrong Subnet Mask Check
    mask_check = check_wrong_subnet_mask(pcs, interfaces, combined_text)
    results.append(mask_check)

    # 3. Gateway Mismatch Check
    gw_check = check_gateway_mismatch(pcs, interfaces)
    results.append(gw_check)

    # 4. Interface Down Check
    intf_check = check_interface_down(interfaces, combined_text)
    results.append(intf_check)

    # 5. Missing VLAN Check
    vlan_check = check_missing_vlan(vlans, combined_text)
    results.append(vlan_check)

    # 6. Missing Route Check
    route_check = check_missing_route(routes, combined_text)
    results.append(route_check)

    # 7. Trunk Mismatch Check
    trunk_check = check_trunk_problems(trunks, combined_text)
    results.append(trunk_check)

    # 8. DHCP Configuration Check
    dhcp_check = check_dhcp_problems(pcs, dhcp_pools, helpers, combined_text)
    results.append(dhcp_check)

    return {"rule_checks": results}


def check_duplicate_ips(interfaces: List[Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Check for duplicate IPs across interfaces or ARP warnings."""
    # Check show ip arp outputs for duplicate entries
    arp_entries = re.findall(r'Internet\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+\S+\s+([0-9a-fA-F\.]{14})', text)
    ip_to_macs = {}
    for ip, mac in arp_entries:
        if ip not in ip_to_macs:
            ip_to_macs[ip] = set()
        ip_to_macs[ip].add(mac.lower())
        
    for ip, macs in ip_to_macs.items():
        if len(macs) > 1:
            return {
                "rule": "duplicate_ip",
                "status": "FAIL",
                "severity": "HIGH",
                "evidence": f"Duplicate IP conflict detected: IP {ip} is bound to multiple MAC addresses: {', '.join(macs)}"
            }

    # Check show ip interface brief
    ips = [i["ip"] for i in interfaces if i["ip"] != "unassigned"]
    dups = set([ip for ip in ips if ips.count(ip) > 1])
    if dups:
        dup_details = []
        for d in dups:
            intfs = [i["interface"] for i in interfaces if i["ip"] == d]
            dup_details.append(f"IP {d} configured on multiple interfaces: {', '.join(intfs)}")
        return {
            "rule": "duplicate_ip",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": " | ".join(dup_details)
        }
        
    # Check if symptoms mentions ARP conflict
    if "arp conflict" in text.lower() or "duplicate ip" in text.lower():
        return {
            "rule": "duplicate_ip",
            "status": "WARNING",
            "severity": "MEDIUM",
            "evidence": "IP address conflict or ARP conflict warnings reported in network symptom notes."
        }
        
    return {
        "rule": "duplicate_ip",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "No duplicate IP addresses or ARP conflicts detected."
    }


def check_wrong_subnet_mask(pcs: List[Dict[str, Any]], interfaces: List[Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Check for inconsistent subnet masks."""
    # Look for subnet mask config mismatch in show outputs
    # e.g., PC has 255.255.255.0, router has 255.255.255.240
    # Let's search running-config subinterfaces/interfaces
    mismatches = []
    
    # Check if we have PCs and interfaces in the same subnet but different masks
    for pc in pcs:
        pc_ip_str = pc["ip"]
        pc_mask_str = pc["mask"]
        pc_gw_str = pc["gateway"]
        
        try:
            pc_net = ipaddress.IPv4Network(f"{pc_ip_str}/{pc_mask_str}", strict=False)
            
            # Find the router interface configured with the gateway IP
            for intf in interfaces:
                if intf["ip"] == pc_gw_str:
                    # Look up running-config for the mask of this interface
                    # e.g. "ip address 192.168.1.1 255.255.255.240"
                    pattern = rf"{re.escape(pc_gw_str)}\s+(\d{{1,3}}\.\d{{1,3}}\.\d{{1,3}}\.\d{{1,3}})"
                    match = re.search(pattern, text)
                    if match:
                        intf_mask = match.group(1)
                        if intf_mask != pc_mask_str:
                            mismatches.append(
                                f"Host IP {pc_ip_str} uses mask {pc_mask_str}, but gateway interface {intf['interface']} ({pc_gw_str}) uses mask {intf_mask}."
                            )
        except ValueError:
            continue

    if mismatches:
        return {
            "rule": "wrong_subnet_mask",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": " | ".join(mismatches)
        }
        
    # Check if subnet mismatch is mentioned or inferred
    if "subnet mask mismatch" in text.lower() or "wrong subnet mask" in text.lower():
        return {
            "rule": "wrong_subnet_mask",
            "status": "WARNING",
            "severity": "MEDIUM",
            "evidence": "Possible wrong subnet mask indicated by diagnostic symptoms."
        }
        
    return {
        "rule": "wrong_subnet_mask",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "No subnet mask discrepancies detected."
    }


def check_gateway_mismatch(pcs: List[Dict[str, Any]], interfaces: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Check if configured default gateway lies outside host's subnet."""
    failures = []
    for pc in pcs:
        ip = pc["ip"]
        mask = pc["mask"]
        gw = pc["gateway"]
        
        if gw == "0.0.0.0" or not gw:
            continue
            
        try:
            network = ipaddress.IPv4Network(f"{ip}/{mask}", strict=False)
            gw_ip = ipaddress.IPv4Address(gw)
            if gw_ip not in network:
                failures.append(f"Gateway {gw} is outside host subnet {network.with_netmask} (Host IP: {ip})")
        except ValueError as e:
            continue

    if failures:
        return {
            "rule": "gateway_mismatch",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": " | ".join(failures)
        }
        
    if pcs and all(pc["gateway"] == "0.0.0.0" for pc in pcs):
        return {
            "rule": "gateway_mismatch",
            "status": "WARNING",
            "severity": "MEDIUM",
            "evidence": "Default gateway is configured as 0.0.0.0 (missing default gateway)."
        }

    return {
        "rule": "gateway_mismatch",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "All hosts have default gateways inside their local subnets."
    }


def check_interface_down(interfaces: List[Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Detect interface status showing down or administratively down."""
    downs = []
    for i in interfaces:
        if i["status"] == "administratively down":
            downs.append(f"Interface {i['interface']} is administratively shut down (down/down)")
        elif i["status"] == "down" or i["protocol"] == "down":
            downs.append(f"Interface {i['interface']} protocol is down (up/down or down/down)")

    if downs:
        return {
            "rule": "interface_down",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": " | ".join(downs)
        }
        
    if "administratively down" in text.lower() or "line protocol is down" in text.lower():
        return {
            "rule": "interface_down",
            "status": "WARNING",
            "severity": "MEDIUM",
            "evidence": "Downed interfaces referenced in running logs or symptoms."
        }

    if not interfaces:
        return {
            "rule": "interface_down",
            "status": "NOT_DETERMINED",
            "severity": "LOW",
            "evidence": "No interface status outputs found in the commands provided."
        }

    return {
        "rule": "interface_down",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "All detected interfaces are active and up/up."
    }


def check_missing_vlan(vlans: Dict[int, Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Detect if an interface configuration references a VLAN that does not exist in the database."""
    # Look for "switchport access vlan X" in config
    access_vlans = re.findall(r'switchport access vlan\s+(\d+)', text, re.IGNORECASE)
    trunk_native_vlans = re.findall(r'switchport trunk native vlan\s+(\d+)', text, re.IGNORECASE)
    
    referenced_vlans = set(int(v) for v in (access_vlans + trunk_native_vlans))
    
    missing = []
    if vlans:  # Only check if we parsed a vlan database
        for rv in referenced_vlans:
            if rv != 1 and rv not in vlans:  # VLAN 1 is always implicitly active
                missing.append(f"VLAN {rv} is assigned to ports but is missing from the VLAN database")
                
    if missing:
        return {
            "rule": "missing_vlan",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": " | ".join(missing)
        }
        
    if "vlan has been deleted" in text.lower() or "missing vlan" in text.lower():
        return {
            "rule": "missing_vlan",
            "status": "WARNING",
            "severity": "MEDIUM",
            "evidence": "Symptoms indicate a potential missing or deleted VLAN."
        }

    if not vlans and not referenced_vlans:
        return {
            "rule": "missing_vlan",
            "status": "NOT_DETERMINED",
            "severity": "LOW",
            "evidence": "No VLAN configuration or database output found."
        }

    return {
        "rule": "missing_vlan",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "All assigned VLANs exist and are active in the switch database."
    }


def check_missing_route(routes: List[Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Verify routing table has static/default routes for remote subnets."""
    # Check if a target remote IP is specified in symptoms but routing table has no default route and no match
    # e.g., 'reach Headquarters Server 10.10.10.100' or 'ping 10.10.10.100'
    target_ips = re.findall(r'(?:ping|reach|server|destination|host)\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', text, re.IGNORECASE)
    
    # Filter target IPs to ignore local loopbacks, local subnets (if we can detect them)
    target_ips = [ip for ip in target_ips if not ip.startswith("127.") and ip != "255.255.255.255"]
    
    if routes and target_ips:
        failures = []
        for tip in set(target_ips):
            ip_addr = ipaddress.IPv4Address(tip)
            # Check if there is any matching route
            has_route = False
            for route in routes:
                subnet_str = route["subnet"]
                try:
                    net = ipaddress.IPv4Network(subnet_str, strict=False)
                    if ip_addr in net:
                        has_route = True
                        break
                except ValueError:
                    continue
            if not has_route:
                # Also check for a default route (0.0.0.0/0)
                has_default = any(r["subnet"] == "0.0.0.0/0" for r in routes)
                if not has_default:
                    failures.append(f"No routing entry or default route to destination network containing {tip}")
                    
        if failures:
            return {
                "rule": "missing_route",
                "status": "FAIL",
                "severity": "HIGH",
                "evidence": " | ".join(failures)
            }

    # If the routing table itself is parsed but completely empty (except connected) and symptoms show routing failure
    if "gateway of last resort is not set" in text.lower() and routes and not any(r["type"] == "S" for r in routes):
        # Check if remote destinations are requested
        if "remote" in text.lower() or "branch" in text.lower() or "internet" in text.lower() or "google" in text.lower():
            return {
                "rule": "missing_route",
                "status": "FAIL",
                "severity": "HIGH",
                "evidence": "Gateway of last resort is not set, and there are no static or dynamic routes to remote networks."
            }

    if not routes:
        return {
            "rule": "missing_route",
            "status": "NOT_DETERMINED",
            "severity": "LOW",
            "evidence": "No routing table ('show ip route') was provided to evaluate."
        }

    return {
        "rule": "missing_route",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "Appropriate routes or default gateways exist in the routing table."
    }


def check_trunk_problems(trunks: List[Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Detect Native VLAN mismatches or missing allowed VLAN trunking errors."""
    # 1. Native VLAN mismatch check
    native_vlans = [t["native_vlan"] for t in trunks if t["native_vlan"] is not None]
    if len(set(native_vlans)) > 1:
        return {
            "rule": "trunk_problems",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": f"Trunk native VLAN mismatch: multiple native VLANs discovered across trunk ports: {list(set(native_vlans))}"
        }
        
    # Check CDP syslog messages for Native VLAN Mismatch
    cdp_match = re.search(r'NATIVE_VLAN_MISMATCH|Native VLAN mismatch discovered on GigabitEthernet(\S+) \((\d+)\), with (\S+) GigabitEthernet(\S+) \((\d+)\)', text)
    if cdp_match:
        return {
            "rule": "trunk_problems",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": "CDP Native VLAN mismatch syslog alert: trunk native VLANs do not match between peers."
        }

    # 2. Allowed VLAN missing check
    # E.g., symptoms mention Finance VLAN 10 down across trunk, show interfaces trunk has Gi0/1 allowed 1,20,99 (VLAN 10 not allowed)
    for t in trunks:
        if t["allowed_vlans"]:
            # Check if there is an explicit request for VLAN 10 or 20 in symptoms but missing from list
            for vlan_req_match in re.finditer(r'VLAN\s*(\d+)', text, re.IGNORECASE):
                vreq = int(vlan_req_match.group(1))
                if vreq not in t["allowed_vlans"] and vreq != 1:
                    return {
                        "rule": "trunk_problems",
                        "status": "FAIL",
                        "severity": "HIGH",
                        "evidence": f"VLAN {vreq} is not in the allowed list on trunk interface {t['interface']} (Allowed: {t['allowed_vlans']})."
                    }

    if "trunking" in text.lower() and "access" in text.lower() and "port mode mismatch" in text.lower():
        return {
            "rule": "trunk_problems",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": "Trunk port mode mismatch: switch link connected to a trunk is misconfigured in access mode."
        }

    if not trunks:
        return {
            "rule": "trunk_problems",
            "status": "NOT_DETERMINED",
            "severity": "LOW",
            "evidence": "No trunk interface data ('show interfaces trunk') was provided."
        }

    return {
        "rule": "trunk_problems",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "Trunk configurations have matching native VLANs and correct allowed VLAN parameters."
    }


def check_dhcp_problems(pcs: List[Dict[str, Any]], dhcp_pools: List[Dict[str, Any]], helpers: List[Dict[str, Any]], text: str) -> Dict[str, Any]:
    """Detect missing pools, missing gateway default-routers, or missing IP helper relay addresses."""
    # 1. APIPA IP Check
    apipa_detected = any(pc["ip"].startswith("169.254.") for pc in pcs)
    
    if apipa_detected:
        # We have a client that failed to get DHCP
        # Why did it fail?
        
        # Check 1.1: Is it in a VLAN but there is no DHCP Relay helper configured?
        # e.g., 'DHCP server is located in VLAN 50' and sub-interface exists without helpers
        if "dhcp server" in text.lower() and "vlan" in text.lower() and not helpers:
            return {
                "rule": "dhcp_problems",
                "status": "FAIL",
                "severity": "HIGH",
                "evidence": "Client got APIPA IP. DHCP server is in a remote VLAN, but no 'ip helper-address' relay is configured on the router sub-interface."
            }
            
        # Check 1.2: DHCP pool is configured but missing 'network' or 'default-router'
        for pool in dhcp_pools:
            if not pool["network"]:
                return {
                    "rule": "dhcp_problems",
                    "status": "FAIL",
                    "severity": "HIGH",
                    "evidence": f"DHCP pool '{pool['name']}' is active but missing a network subnet definition."
                }
            if not pool["gateway"]:
                return {
                    "rule": "dhcp_problems",
                    "status": "WARNING",
                    "severity": "MEDIUM",
                    "evidence": f"DHCP pool '{pool['name']}' network exists, but is missing the default-router gateway configuration."
                }
                
        # Check 1.3: Pool exhaustion
        if "max capacity of pool reached" in text.lower() or "utilization mark is 100" in text.lower():
            return {
                "rule": "dhcp_problems",
                "status": "FAIL",
                "severity": "HIGH",
                "evidence": "DHCP address scope exhaustion: All available addresses in the pool have been allocated."
            }

        return {
            "rule": "dhcp_problems",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": "Clients assigned APIPA autoconfigured addresses (169.254.x.x), indicating a DHCP failure or unreachable server."
        }

    # 2. Host has IP but default gateway is 0.0.0.0
    for pc in pcs:
        if pc["ip"] != "0.0.0.0" and not pc["ip"].startswith("169.254."):
            if pc["gateway"] == "0.0.0.0":
                # Check if DHCP pool in running-config lacks default-router
                for pool in dhcp_pools:
                    if not pool["gateway"]:
                        return {
                            "rule": "dhcp_problems",
                            "status": "FAIL",
                            "severity": "HIGH",
                            "evidence": f"Host received IP but gateway is 0.0.0.0 because DHCP pool '{pool['name']}' lacks the 'default-router' configuration."
                        }

    # 3. Global service disabled check
    if "no service dhcp" in text.lower():
        return {
            "rule": "dhcp_problems",
            "status": "FAIL",
            "severity": "HIGH",
            "evidence": "DHCP service is globally disabled on the device ('no service dhcp')."
        }

    if not dhcp_pools and not helpers and not pcs:
        return {
            "rule": "dhcp_problems",
            "status": "NOT_DETERMINED",
            "severity": "LOW",
            "evidence": "No DHCP client states, helper configurations, or DHCP pools were provided."
        }

    return {
        "rule": "dhcp_problems",
        "status": "PASS",
        "severity": "LOW",
        "evidence": "DHCP configuration rules passed. Pools and relays are correctly defined."
    }
