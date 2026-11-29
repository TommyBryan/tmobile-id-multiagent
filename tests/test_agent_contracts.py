import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / "agents"
AGENTS = ["intake", "discovery", "learner_data"]
AGENTS_WITH_GATES = ["intake", "discovery"]  # learner_data: source defines no gate
SCHEMA_DIRS = {(ROOT / "schemas" / d).resolve() for d in ("canonical", "services")}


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

    def test_every_schema_ref_resolves_to_a_schema_file(self):
        files = [AGENTS_DIR / a / "contract.json" for a in AGENTS]
        files += sorted(AGENTS_DIR.glob("*/tools/*.json"))
        for path in files:
            refs = list(find_refs(load_json(path)))
            self.assertTrue(refs, f"{path} has no $ref")
            for ref in refs:
                with self.subTest(file=str(path.relative_to(ROOT)), ref=ref):
                    target = (path.parent / ref).resolve()
                    self.assertTrue(target.is_file(), f"{ref} does not exist")
                    self.assertIn(target.parent, SCHEMA_DIRS)
                    self.assertTrue(target.name.endswith(".schema.json"))

    def test_contract_path_fields_point_to_existing_files(self):
        for agent in AGENTS:
            for tool in self.contract(agent).get("allowed_tools", []):
                for key in ("definition", "contract"):
                    if key in tool:
                        with self.subTest(agent=agent, tool=tool["name"], key=key):
                            self.assertTrue((ROOT / tool[key]).is_file())

    def test_no_agent_may_satisfy_its_own_gate(self):
        for agent in AGENTS:
            gates = self.contract(agent)["human_gates"]
            if agent in AGENTS_WITH_GATES:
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

    def test_learner_data_is_read_only(self):
        contract = self.contract("learner_data")
        self.assertEqual(contract["access_mode"], "read-only")
        for tool in contract["allowed_tools"]:
            with self.subTest(tool=tool["name"]):
                self.assertEqual(tool["access"], "read-only")
        self.assertIn("write_workday", contract["forbidden_actions"])
        self.assertIn("write_onpoint", contract["forbidden_actions"])

    def test_learner_data_caches_per_case(self):
        self.assertEqual(self.contract("learner_data")["caching"]["scope"], "per case")


class TestSkillEvidenceTool(unittest.TestCase):
    """The Discovery tool contract (v6 §13) must map onto the §5.4 request schema."""

    def setUp(self):
        self.tool = load_json(AGENTS_DIR / "discovery" / "tools" / "get_skill_evidence.json")
        self.schema = load_json(ROOT / "schemas" / "services" / "skill_evidence_request.schema.json")

    def schema_node(self, dotted):
        node = self.schema
        for part in dotted.split("."):
            node = node["properties"][part]
        return node

    def required_at(self, dotted):
        parent, _, leaf = dotted.rpartition(".")
        node = self.schema
        for part in filter(None, parent.split(".")):
            node = node["properties"][part]
        return leaf in node.get("required", [])

    def test_request_schema_is_valid_draft_2020_12(self):
        from jsonschema import Draft202012Validator

        self.assertEqual(self.schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        Draft202012Validator.check_schema(self.schema)

    def test_every_argument_maps_to_a_request_field(self):
        for arg, spec in self.tool["arguments"].items():
            with self.subTest(arg=arg):
                self.schema_node(spec["maps_to"])
                self.assertEqual(spec["required"], self.required_at(spec["maps_to"]))

    def test_request_built_from_tool_validates(self):
        from jsonschema import Draft202012Validator

        fixed = self.tool["fixed_by_orchestrator"]
        request = {
            "case_id": "CASE-1",
            "requesting_component": fixed["requesting_component"],
            "population": {"population_id": "POP-1", "role": "Role"},
            "diagnostic_context": {"business_problem": "Problem"},
            "options": {
                "aggregate_only": fixed["options.aggregate_only"],
                "minimum_population_coverage": fixed["options.minimum_population_coverage"]["v6_template_value"],
                "freshness_days": fixed["options.freshness_days"]["v6_template_value"],
                "max_results": fixed["options.max_results"]["v6_template_value"],
            },
        }
        self.assertEqual(list(Draft202012Validator(self.schema).iter_errors(request)), [])

    def test_discovery_cannot_request_individual_level_data(self):
        self.assertIs(self.tool["fixed_by_orchestrator"]["options.aggregate_only"], True)
        self.assertEqual(self.schema_node("options.aggregate_only"), {"const": True})


if __name__ == "__main__":
    unittest.main()
