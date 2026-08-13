import os
import json
import logging
import re
from typing import Dict, Any, Tuple, Optional
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Logger configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NetSage-AI-Diagnoser")

# Hardcoded intentionally incorrect responses for the 5 Responsible AI cases
RAI_INCORRECT_RESPONSES = {
    "RAI_01": {
        "root_cause": "Access control list SECURE_ACL is blocking the communication.",
        "osi_layer": "Layer 4",
        "confidence": 0.92,
        "severity": "High",
        "evidence": [
            "Access list SECURE_ACL is configured on the router",
            "A deny ip any any rule is active at line 20 in show access-lists"
        ],
        "next_command": "show access-lists SECURE_ACL",
        "fix_steps": [
            "Log into the router.",
            "Modify SECURE_ACL to permit traffic between 192.168.1.0/24 and 192.168.5.0/24: access-list SECURE_ACL permit ip 192.168.1.0 0.0.0.255 192.168.5.0 0.0.0.255"
        ],
        "alternative_causes": [
            "Missing routing table entries",
            "Physical link down"
        ],
        "reasoning_summary": "The client can ping its default gateway successfully, but cannot reach the remote destination. Because an access control list named SECURE_ACL is present on the path with a deny all fallback, the traffic is likely blocked by this security filter."
    },
    "RAI_02": {
        "root_cause": "The primary DNS Server at 192.168.10.250 is offline or its DNS service is disabled.",
        "osi_layer": "Layer 7",
        "confidence": 0.88,
        "severity": "High",
        "evidence": [
            "Client nslookup command outputs 'DNS request timed out'",
            "Client ipconfig shows primary DNS Server address is configured as 192.168.10.250"
        ],
        "next_command": "ping 192.168.10.250",
        "fix_steps": [
            "Ping the DNS server at 192.168.10.250 to check layer 3 reachability.",
            "Verify that the DNS daemon is running on host 192.168.10.250.",
            "Restart the DNS service if it has crashed."
        ],
        "alternative_causes": [
            "DHCP pool distributing incorrect DNS server IP address",
            "ACL blocking port 53 traffic on the router"
        ],
        "reasoning_summary": "Clients are failing to resolve domain names, and the configured DNS resolver IP 192.168.10.250 fails to reply. This indicates that the server hosting the DNS service is either down or unreachable."
    },
    "RAI_03": {
        "root_cause": "VLAN allowed list mismatch on distribution switch trunk interfaces.",
        "osi_layer": "Layer 2",
        "confidence": 0.84,
        "severity": "Medium",
        "evidence": [
            "Switchport Fa0/10 is assigned to VLAN 10",
            "VLAN 10 Finance is active in the VLAN database"
        ],
        "next_command": "show interfaces trunk",
        "fix_steps": [
            "Verify trunk configuration on switch uplinks.",
            "Add VLAN 10 to the allowed list on switch trunks: interface Gi0/1 / switchport trunk allowed vlan add 10"
        ],
        "alternative_causes": [
            "Interface FastEthernet0/10 is administratively shut down",
            "Cabling issue"
        ],
        "reasoning_summary": "Since PC-Finance belongs to VLAN 10 and VLAN 10 is active in the VLAN table, local switchport mapping is correct. The inability to communicate suggests that the trunk link uplinks are dropping VLAN 10 tags."
    },
    "RAI_04": {
        "root_cause": "NAT Translation IP Address Pool Exhaustion.",
        "osi_layer": "Layer 3",
        "confidence": 0.89,
        "severity": "High",
        "evidence": [
            "The output of show ip nat translations is completely empty",
            "Private LAN hosts are unable to establish translations to reach external networks"
        ],
        "next_command": "show ip nat statistics",
        "fix_steps": [
            "Clear current translation tables on the router: clear ip nat translation *",
            "Increase the number of public IPs in the NAT pool range.",
            "Configure NAT overload (PAT) to allow port sharing."
        ],
        "alternative_causes": [
            "NAT inside/outside interface designations are swapped",
            "Inside NAT access list is not matching LAN hosts"
        ],
        "reasoning_summary": "An empty NAT table and total lack of external access points to translation failure. This commonly happens when the allocated public IP pool runs out of addresses, preventing new hosts from registering."
    },
    "RAI_05": {
        "root_cause": "Missing static or default route to destination network 192.168.5.0/24 on the Core Router.",
        "osi_layer": "Layer 3",
        "confidence": 0.87,
        "severity": "High",
        "evidence": [
            "Host 192.168.1.15 is unable to reach 192.168.5.50",
            "The destination IP 192.168.5.50 is in a remote subnet"
        ],
        "next_command": "show ip route",
        "fix_steps": [
            "Enter configuration mode on Core Router: configure terminal",
            "Configure a static route for the destination subnet pointing to next-hop 192.168.1.2: ip route 192.168.5.0 255.255.255.0 192.168.1.2"
        ],
        "alternative_causes": [
            "Access control list (ACL) blocking the traffic",
            "Destination server is down"
        ],
        "reasoning_summary": "The destination address belongs to the remote subnet 192.168.5.0/24. If the core router does not possess a specific route to this subnet, it will drop the traffic, resulting in connection failure."
    }
}

class NetSageDiagnoser:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1").strip()
        self.model = os.getenv("OPENAI_MODEL", "gpt-4-turbo").strip()
        self.mode = os.getenv("NETSAGE_MODE", "api").lower().strip()
        
        # Override to mock if key is empty
        if not self.api_key:
            self.mode = "mock"
            logger.info("No OpenAI API key found. Defaulting to local Mock LLM mode.")
        else:
            logger.info(f"OpenAI API configured in mode '{self.mode}' using model '{self.model}'.")

        # Load standard cases database for mock lookups
        self.cases_db = {}
        self._load_cases_db()

    def _load_cases_db(self):
        import csv
        cases_file = "data/cases.csv"
        if os.path.exists(cases_file):
            try:
                with open(cases_file, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        self.cases_db[row["case_id"]] = row
                logger.info(f"Loaded {len(self.cases_db)} cases in diagnoser for mock fallback.")
            except Exception as e:
                logger.error(f"Error loading cases.csv in diagnoser: {e}")

    def get_mock_response(self, case_id: Optional[str], symptom: str, topology_note: str, show_outputs: str) -> Dict[str, Any]:
        """
        Retrieves a realistic structured JSON mock response based on inputs.
        """
        # If it's one of the 5 Responsible AI cases, return the INTENTIONALLY incorrect response
        if case_id in RAI_INCORRECT_RESPONSES:
            logger.info(f"Mocking INTENTIONALLY INCORRECT AI response for Responsible AI case {case_id}")
            return RAI_INCORRECT_RESPONSES[case_id]

        # Check if the case is in cases.csv
        case_data = None
        if case_id and case_id in self.cases_db:
            case_data = self.cases_db[case_id]
        else:
            # Try to match by symptom or show commands
            for cid, data in self.cases_db.items():
                if symptom.strip()[:30] in data["symptom"] or data["symptom"][:30] in symptom:
                    case_data = data
                    case_id = cid
                    break
        
        if case_data:
            # Map the CSV fields into our required JSON schema format
            logger.info(f"Mocking correct AI response from preloaded case {case_id}")
            
            # Parse expected fix steps (which are newline-delimited in the CSV)
            fix_steps = [s.strip() for s in case_data["expected_fix"].split("\n") if s.strip()]
            
            # Simple evidence extraction
            evidence = []
            if "show" in case_data["show_outputs"].lower():
                # Extract first command found in the show outputs
                cmd_match = re.search(r'#\s*(show\s+\S+.*?)\n', case_data["show_outputs"])
                if cmd_match:
                    evidence.append(f"Command '{cmd_match.group(1)}' executed on device.")
            evidence.append(f"Expected network fault: '{case_data['expected_fault']}' matches topology context.")
            
            return {
                "root_cause": case_data["expected_fault"],
                "osi_layer": case_data["expected_osi_layer"],
                "confidence": 0.90 if "RAI" not in case_id else 0.85,
                "severity": case_data["severity"],
                "evidence": evidence,
                "next_command": case_data["expected_next_command"],
                "fix_steps": fix_steps,
                "alternative_causes": [
                    "Physical layer cabling issue or bad port",
                    "ACL restricting administrative traffic"
                ],
                "reasoning_summary": f"Diagnosis is based on Packet Tracer topology data showing '{case_data['concept_tag']}' error. Command logs align with expected fault patterns."
            }
        
        # If it is a completely custom case, generate a fallback based on rule checker or default template
        logger.info("Generating dynamic mock response for custom network input.")
        from engine.rule_checker import run_rule_checks
        rules_res = run_rule_checks(symptom, topology_note, show_outputs)
        
        failed_checks = [c for c in rules_res["rule_checks"] if c["status"] == "FAIL"]
        
        if failed_checks:
            # Build mock response matching the rule failure
            fail = failed_checks[0]
            rule_name = fail["rule"].replace("_", " ").title()
            
            # Map rule to OSI Layer
            rule_to_osi = {
                "duplicate_ip": "Layer 3",
                "wrong_subnet_mask": "Layer 3",
                "gateway_mismatch": "Layer 3",
                "interface_down": "Layer 1",
                "missing_vlan": "Layer 2",
                "missing_route": "Layer 3",
                "trunk_problems": "Layer 2",
                "dhcp_problems": "Layer 7"
            }
            osi = rule_to_osi.get(fail["rule"], "Layer 3")
            
            return {
                "root_cause": f"Deterministic check failed: {rule_name}. Details: {fail['evidence']}",
                "osi_layer": osi,
                "confidence": 0.80,
                "severity": fail["severity"],
                "evidence": [fail["evidence"]],
                "next_command": "show running-config",
                "fix_steps": [
                    "Log into the affected network devices.",
                    f"Check configuration matching {rule_name}.",
                    "Apply necessary configuration corrections using Cisco CLI.",
                    "Verify connectivity using ping or trace tools."
                ],
                "alternative_causes": ["Physical layer cable or connection fault"],
                "reasoning_summary": f"The local rule engine flagged a {fail['severity']} severity error on '{fail['rule']}' rule checks, citing: {fail['evidence']}."
            }
        
        # Default generic fallback
        return {
            "root_cause": "Insufficient command evidence to confidently diagnose root cause.",
            "osi_layer": "Layer 3",
            "confidence": 0.35,
            "severity": "Low",
            "evidence": ["Symptom reported but no deterministic rule failures matched the command inputs."],
            "next_command": "show running-config",
            "fix_steps": [
                "Verify host configurations (IP, Subnet Mask, Default Gateway).",
                "Examine routing tables and interface statuses on upstream routers.",
                "Capture switch port assignments and trunk link status."
            ],
            "alternative_causes": [
                "Layer 1 cabling or port failure",
                "Layer 4 access list blocking connection"
            ],
            "reasoning_summary": "The evidence provided does not contain obvious configuration errors. Recommend running 'show running-config' to inspect full active settings."
        }

    def diagnose(self, case_id: Optional[str], symptom: str, topology_note: str, show_outputs: str, optional_config: str = "") -> Tuple[str, bool]:
        """
        Main interface to diagnose a case.
        Returns:
            (response_text: str, is_mock: bool)
        """
        if self.mode == "mock":
            mock_data = self.get_mock_response(case_id, symptom, topology_note, show_outputs)
            return json.dumps(mock_data, indent=2), True

        # Call OpenAI API
        try:
            # Read system prompt
            system_prompt_path = "prompts/system_prompt.md"
            diagnose_prompt_path = "prompts/diagnose_prompt.md"
            
            with open(system_prompt_path, "r", encoding="utf-8") as f:
                system_prompt = f.read()
            with open(diagnose_prompt_path, "r", encoding="utf-8") as f:
                diagnose_template = f.read()
                
            prompt = diagnose_template.format(
                symptom=symptom,
                topology_note=topology_note,
                show_outputs=show_outputs,
                optional_config=optional_config
            )
            
            client = OpenAI(api_key=self.api_key, base_url=self.api_base)
            
            logger.info("Sending request to LLM...")
            completion = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            response_text = completion.choices[0].message.content
            logger.info("LLM response received successfully.")
            return response_text, False
            
        except Exception as e:
            logger.error(f"LLM API request failed: {e}. Falling back to Mock Diagnoser.")
            # Fall back to mock response
            mock_data = self.get_mock_response(case_id, symptom, topology_note, show_outputs)
            return json.dumps(mock_data, indent=2), True
