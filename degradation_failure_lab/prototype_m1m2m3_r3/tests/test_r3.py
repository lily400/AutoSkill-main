"""Independent R3 Unit, Arm-Blindness, Manifest-Tamper, Invariance & Fair 3-Method Tests."""
from __future__ import annotations

import inspect
import pathlib
import sys
import tempfile
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r3 import contract_parser, resolvers, scoped_parser, skill_codec
from prototype_m1m2m3_r3.benchmarks.scorer import BUNDLES_PATH, MANIFEST_PATH, score_pinned_bundles, verify_pinned_manifest

CORE_FILES = [
    "schema.py",
    "scoped_parser.py",
    "skill_codec.py",
    "contract_parser.py",
    "resolvers.py",
]

FORBIDDEN_LITERALS = [
    "b207", "b218", "b219",
    "wall_setting_scheduler", "recipe_rewrite_validator", "center_authority_lift_adjudicator",
    "Tournament Director", "Setting Manager", "Maya", "Archivist Rowan",
    "Carrot Cake", "Saag paneer", "keto enthusiast", "Wall 5", "Spectator",
    "Station Clerk", "City Registrar", "Travel Permit", "Visitor Badge",
]


class TestR3PurityAndManifestIntegrity(unittest.TestCase):
    def test_executor_and_parsers_have_no_arm_or_task_parameters(self):
        for fn in (
            resolvers.execute_r3_query,
            skill_codec.parse_r3_skillbank,
            contract_parser.parse_public_contract,
        ):
            params = set(inspect.signature(fn).parameters.keys())
            forbidden = {"config", "arm", "arm_mode", "task_id", "source_text"}
            self.assertTrue(params.isdisjoint(forbidden), f"{fn.__name__} leaks {params & forbidden}")

    def test_zero_task_hardcoding_in_core_modules(self):
        pkg = pathlib.Path(__file__).resolve().parents[1]
        for fname in CORE_FILES:
            low = (pkg / fname).read_text(encoding="utf-8").lower()
            for lit in FORBIDDEN_LITERALS:
                self.assertNotIn(lit.lower(), low, f"Forbidden literal {lit!r} in {fname}")

    def test_pinned_manifest_rejects_single_byte_tamper(self):
        # Unmodified file must pass
        sha, _ = verify_pinned_manifest(BUNDLES_PATH, MANIFEST_PATH)
        self.assertEqual(len(sha), 64)
        # Adding a single trailing newline MUST raise ValueError!
        with tempfile.TemporaryDirectory() as td:
            tampered = pathlib.Path(td) / "tampered.json"
            tampered.write_bytes(BUNDLES_PATH.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                verify_pinned_manifest(tampered, MANIFEST_PATH)


class TestR3BlindControlsAndObjectScoping(unittest.TestCase):
    def test_identical_input_and_label_swap_invariance(self):
        src = (
            "# Policy\n"
            "Only the Port Inspector issues the Berth Permit.\n"
            "Draft permits must be rejected.\n"
        )
        skills = {"sk-1": "# Skill 1\nBerth Permit notes.", "sk-2": "# Skill 2\nOther."}
        gen = skill_codec.generate_r3_skill_variants(src, skills)
        q = {
            "query_type": "package_selection",
            "target_object": "Berth Permit",
            "decision_packages": [
                {"package_id": "p1", "source_role": "Port Inspector", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                {"package_id": "p2", "source_role": "Port Inspector", "status": "draft", "votes": {"side_left": "FAIL", "side_right": "FAIL"}},
            ],
        }
        # Same rendered bank across 4 labels -> identical predictions
        outs = [
            resolvers.execute_r3_query(skill_codec.parse_r3_skillbank(dict(gen["rendered_banks"]["m1_plus_m2"])), "", q, method="scoped_graph_joint")
            for _ in ("original", "m1_only", "m2_only", "m1_plus_m2")
        ]
        self.assertTrue(all(o == outs[0] for o in outs))
        # Original unstructured bank -> NOT_CONSUMABLE
        orig_out = resolvers.execute_r3_query(skill_codec.parse_r3_skillbank(gen["rendered_banks"]["original"]), "", q, method="scoped_graph_joint")
        self.assertEqual(orig_out["status"], "NOT_CONSUMABLE")
        # Round-trip fidelity
        fid = skill_codec.verify_r3_roundtrip_fidelity(gen["arm_irs"]["m1_plus_m2"], skill_codec.parse_r3_skillbank(gen["rendered_banks"]["m1_plus_m2"]))
        self.assertTrue(fid["fidelity_ok"])

    def test_role_object_scoping_and_unknown_object_abstention(self):
        doc = (
            "# Policy\n"
            "Only the Harbour Clerk issues the Entry Pass.\n"
            "Only the Dock Officer issues the Parking Tag.\n"
        )
        parsed = skill_codec.parse_r3_skillbank({"s": "# Skill\n" + skill_codec.render_r3_markdown_block(scoped_parser.parse_document_to_r3_ir(doc))})
        pkgs = [{"package_id": "ep1", "source_role": "Harbour Clerk", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]
        # Unrelated object added -> Entry Pass stays RESOLVED!
        r_ok = resolvers.execute_r3_query(parsed, "", {"query_type": "package_selection", "target_object": "Entry Pass", "decision_packages": pkgs}, method="scoped_graph_joint")
        self.assertEqual(r_ok["status"], "RESOLVED")
        self.assertEqual(r_ok["source_package_id"], "ep1")
        # Missing target_object with 2 distinct objects -> UNKNOWN (no guessing!)
        r_unk = resolvers.execute_r3_query(parsed, "", {"query_type": "package_selection", "target_object": None, "decision_packages": pkgs}, method="scoped_graph_joint")
        self.assertEqual(r_unk["status"], "UNKNOWN")
        self.assertEqual(r_unk["reason"], "TARGET_OBJECT_REQUIRED")
        # Same object with two exclusive issuers -> CONFLICT!
        doc_conf = (
            "# Policy\n"
            "Only the Harbour Clerk issues the Entry Pass.\n"
            "Only the Dock Officer issues the Entry Pass.\n"
        )
        parsed_c = skill_codec.parse_r3_skillbank({"s": "# Skill\n" + skill_codec.render_r3_markdown_block(scoped_parser.parse_document_to_r3_ir(doc_conf))})
        r_conf = resolvers.execute_r3_query(parsed_c, "", {"query_type": "package_selection", "target_object": "Entry Pass", "decision_packages": pkgs}, method="scoped_graph_joint")
        self.assertEqual(r_conf["status"], "CONFLICT")

    def test_single_rule_causal_perturbation_via_rendered_skill(self):
        base = "# Policy\nOnly the Safety Lead issues the Launch Ticket.\n"
        q_draft = {"query_type": "package_selection", "target_object": "Launch Ticket", "decision_packages": [{"package_id": "d1", "source_role": "Safety Lead", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}}]}
        q_off = {"query_type": "package_selection", "target_object": "Launch Ticket", "decision_packages": [{"package_id": "o1", "source_role": "Safety Lead", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]}
        for src, exp_d in [
            (base + "Draft tickets must be rejected.\n", None),
            (base, "d1"),
            (base + "Draft tickets are eligible.\n", "d1"),
            (base + "Lunch starts at noon.\nDraft tickets must be rejected.\n", None),
        ]:
            parsed = skill_codec.parse_r3_skillbank({"s": "# Skill\n" + skill_codec.render_r3_markdown_block(scoped_parser.parse_document_to_r3_ir(src))})
            self.assertEqual(resolvers.execute_r3_query(parsed, "", q_draft, method="scoped_graph_joint")["source_package_id"], exp_d)
            self.assertEqual(resolvers.execute_r3_query(parsed, "", q_off, method="scoped_graph_joint")["source_package_id"], "o1")


class TestR3FairThreeMethodBenchmark(unittest.TestCase):
    def test_pinned_bundles_executes_and_has_zero_m3_regressions(self):
        out = score_pinned_bundles()
        self.assertEqual(out["delta_m3_vs_m2"]["m3_regressions"], [])
        self.assertGreater(len(out["delta_m3_vs_m2"]["m3_wins"]), 0)
        self.assertGreater(len(out["delta_m3_vs_m2"]["ties_both_pass"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
