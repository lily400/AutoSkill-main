"""Independent R2 Unit, Arm-Blindness, Causal-Perturbation & Held-Out Verification Suite."""
from __future__ import annotations

import inspect
import pathlib
import sys
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r2 import contract_parser, executor, generator, m1_extractor, m2_extractor, skill_parser
from prototype_m1m2m3_r2.controls import (
    run_challenges_regression,
    run_identical_input_and_label_swap_controls,
    run_single_rule_causal_perturbation,
)
from prototype_m1m2m3_r2.heldout_validation.scorer import score_frozen_heldout

CORE_FILES = [
    "schema.py",
    "m1_extractor.py",
    "m2_extractor.py",
    "generator.py",
    "skill_parser.py",
    "contract_parser.py",
    "executor.py",
]

FORBIDDEN_TASK_LITERALS = [
    "b207", "b218", "b219",
    "wall_setting_scheduler", "recipe_rewrite_validator", "center_authority_lift_adjudicator",
    "Tournament Director", "Setting Manager", "Maya", "Archivist Rowan",
    "Carrot Cake", "Saag paneer", "keto enthusiast", "Wall 5", "Spectator",
    "Station Clerk", "City Registrar", "Customs Inspector", "Port Authority",
]


class TestR2ArmBlindnessAndPurity(unittest.TestCase):
    def test_executor_and_parsers_have_no_arm_or_task_parameters(self):
        for fn in (
            executor.execute_query,
            skill_parser.parse_rendered_skillbank,
            contract_parser.parse_public_contract,
        ):
            params = set(inspect.signature(fn).parameters.keys())
            forbidden_params = {"config", "arm", "arm_mode", "task_id", "source_text"}
            self.assertTrue(
                params.isdisjoint(forbidden_params),
                f"{fn.__name__} leaks forbidden parameter(s): {params & forbidden_params}",
            )

    def test_zero_task_or_challenge_hardcoding_in_core_modules(self):
        pkg = pathlib.Path(__file__).resolve().parents[1]
        for fname in CORE_FILES:
            low = (pkg / fname).read_text(encoding="utf-8").lower()
            for lit in FORBIDDEN_TASK_LITERALS:
                self.assertNotIn(lit.lower(), low, f"Forbidden literal {lit!r} in {fname}")

    def test_identical_input_and_label_swap_invariance(self):
        src = (
            "# Policy\n"
            "Only the Harbor Master issues the Berth Permit.\n"
            "Submit final notice to the Pilot Office.\n"
            "Draft permits must be rejected.\n"
            "If an eligible permit supersedes an older permit, discard the superseded permit.\n"
        )
        skills = {
            "sk-1": "# Skill 1\nBerth Permit and draft handling.",
            "sk-2": "# Skill 2\nGeneral port overview.",
        }
        queries = [
            {
                "query_type": "package_selection",
                "decision_packages": [
                    {"package_id": "p1", "source_role": "Harbor Master", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                    {"package_id": "p2", "source_role": "Harbor Master", "status": "draft", "supersedes": "p1", "votes": {"side_left": "FAIL", "side_right": "FAIL"}},
                ],
            }
        ]
        res = run_identical_input_and_label_swap_controls(src, skills, "", queries)
        self.assertTrue(res["all_controls_passed"], f"Invariance failure: {res}")

    def test_rendered_skill_roundtrip_fidelity_and_original_not_consumable(self):
        src = (
            "# Policy\n"
            "Only the Audit Director issues the Compliance Packet.\n"
            "Users may not receive the Compliance Packet from the Guest Desk.\n"
            "Draft packets must be rejected.\n"
            "Escalate an audit finding over 14 days old.\n"
            "If an eligible packet supersedes another, discard the superseded one.\n"
        )
        skills = {"s1": "# Skill 1\nCompliance Packet.", "s2": "# Skill 2\nMisc."}
        gen = generator.generate_four_arm_artifacts(src, skills, max_target_files=1)
        for arm in ("original", "m1_only", "m2_only", "m1_plus_m2"):
            parsed = skill_parser.parse_rendered_skillbank(gen["rendered_banks"][arm])
            fid = skill_parser.verify_roundtrip_fidelity(gen["arm_irs"][arm], parsed)
            self.assertTrue(fid["fidelity_ok"], f"Round-trip fidelity failed for {arm}: {fid}")
            if arm == "original":
                self.assertFalse(parsed.consumable)
                out = executor.execute_query(parsed, "", {"query_type": "package_selection", "decision_packages": []})
                self.assertEqual(out["status"], "NOT_CONSUMABLE")


class TestR2CausalPerturbationAndRegression(unittest.TestCase):
    def test_single_rule_causal_perturbation(self):
        rows = run_single_rule_causal_perturbation()
        self.assertEqual(len(rows), 4)
        for r in rows:
            self.assertTrue(r["causal_check_passed"], f"Causal perturbation failed: {r}")

    def test_challenges_10_developer_regression(self):
        rows = run_challenges_regression()
        self.assertEqual(len(rows), 10)
        failed = [r for r in rows if not r["pass"]]
        self.assertEqual(failed, [], f"Failed challenges.py cases: {failed}")

    def test_frozen_heldout_executes_without_false_positives(self):
        sha, counts, rows = score_frozen_heldout(arm_mode="m1_plus_m2", via_rendered_skill=True)
        self.assertEqual(len(sha), 64)
        self.assertEqual(len(rows), 18)
        self.assertEqual(counts.get("FALSE_POSITIVE", 0), 0, f"Unexpected false positives: {[r for r in rows if r['classification'] == 'FALSE_POSITIVE']}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
