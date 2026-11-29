import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / "agents"
AGENTS = ["intake", "discovery"]


def load_json(path):
    with open(path) as f:
        return json.load(f)


def find_refs(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref":
                yield value
            else:
                yield from find_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from find_refs(item)


class TestAgentContracts(unittest.TestCase):
    def contract(self, agent):
        return load_json(AGENTS_DIR / agent / "contract.json")

    def test_each_agent_has_prompt_and_contract(self):
        for agent in AGENTS:
            with self.subTest(agent=agent):
                self.assertTrue((AGENTS_DIR / agent / "prompt.md").is_file())
                contract = self.contract(agent)
                self.assertEqual(contract["agent"], agent)
                self.assertTrue((ROOT / contract["prompt"]).is_file())

    def test_every_schema_ref_resolves_to_a_canonical_schema(self):
        for agent in AGENTS:
            contract_dir = AGENTS_DIR / agent
            refs = list(find_refs(self.contract(agent)))
            self.assertTrue(refs, f"{agent} contract has no $ref")
            for ref in refs:
                with self.subTest(agent=agent, ref=ref):
                    target = (contract_dir / ref).resolve()
                    self.assertTrue(target.is_file(), f"{ref} does not exist")
                    self.assertEqual(target.parent, (ROOT / "schemas" / "canonical").resolve())

    def test_no_agent_may_satisfy_its_own_gate(self):
        for agent in AGENTS:
            gates = self.contract(agent)["human_gates"]
            self.assertTrue(gates, f"{agent} declares no human gates")
            for gate in gates:
                with self.subTest(agent=agent, gate=gate["gate"]):
                    self.assertIs(gate["agent_may_satisfy"], False)

    def test_intake_routes_are_allowed_routing_decisions(self):
        schema = load_json(ROOT / "schemas" / "canonical" / "intake_object.schema.json")
        allowed_routes = set(schema["properties"]["routing_decision"]["enum"])
        allowed_types = set(schema["properties"]["request_type"]["enum"])
        routing = self.contract("intake")["routing"]
        for request_type in ("Capability Gap", "Content Update", "Event/Cohort Administration",
                             "Learner Assignment", "Communication"):
            with self.subTest(request_type=request_type):
                self.assertIn(request_type, allowed_types)
                self.assertIn(routing[request_type], allowed_routes)
        self.assertEqual(routing["Capability Gap"], "Discovery Agent")
        self.assertEqual(routing["suspected_duplicate"], "Human Review")

    def test_discovery_root_cause_types_match_schema_description(self):
        # The source schema lists the allowed values only in the description (no enum),
        # so the contract carries them for the orchestrator to enforce.
        schema = load_json(ROOT / "schemas" / "canonical" / "diagnosis_object.schema.json")
        field = schema["properties"]["root_causes"]["items"]["properties"]["type"]
        self.assertNotIn("enum", field)
        listed = [v.strip() for v in field["description"].split("|")]
        self.assertEqual(self.contract("discovery")["allowed_root_cause_types"], listed)

    def test_discovery_stops_at_diagnosis_acceptance_before_brief_writer(self):
        gates = {g["gate"]: g for g in self.contract("discovery")["human_gates"]}
        self.assertIn("diagnosis_acceptance", gates)
        self.assertIn("brief_writer", gates["diagnosis_acceptance"]["blocks"])


if __name__ == "__main__":
    unittest.main()
