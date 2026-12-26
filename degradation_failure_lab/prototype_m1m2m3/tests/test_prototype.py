"""Automated unit, anti-hardcoding, determinism, and counterfactual tests for prototype_m1m2m3."""
from __future__ import annotations

import pathlib
import sys
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3.compiler import compile_upstream, measure_variant_diffs, render_four_variants
from prototype_m1m2m3.downstream_merge import merge_with_public_contract
from prototype_m1m2m3.m3_verifier import (
    run_unseen_synthetic_suite,
    verify_b207_counterfactuals,
    verify_b218_counterfactuals,
    verify_b219_counterfactuals,
)

FORBIDDEN_LITERALS = [
    "b207", "b218", "b219",
    "wall_setting_scheduler", "recipe_rewrite_validator", "center_authority_lift_adjudicator",
    "Tournament Director", "Setting Manager", "Maya", "Archivist Rowan",
    "Carrot Cake", "Saag paneer", "keto enthusiast", "Wall 5", "Spectator",
]

CORE_MODULE_FILES = [
    "schema.py",
    "m1_anchors.py",
    "m2_eligibility.py",
    "compiler.py",
    "downstream_merge.py",
]


class TestZeroHardcodingAndInvariants(unittest.TestCase):
    def test_zero_task_specific_hardcoding_in_core_modules(self):
        pkg_dir = pathlib.Path(__file__).resolve().parents[1]
        for fname in CORE_MODULE_FILES:
            text = (pkg_dir / fname).read_text(encoding="utf-8")
            low = text.lower()
            for lit in FORBIDDEN_LITERALS:
                self.assertNotIn(
                    lit.lower(),
                    low,
                    f"Forbidden task-specific literal {lit!r} found in core module {fname}",
                )

    def test_determinism_and_fixed_subset_rendering(self):
        doc = (
            "# System Context\n"
            "You receive the Clearance Dossier from the Compliance Lead.\n"
            "You must submit the final decision to the Audit Board.\n"
            "Ignore draft and revoked dossiers.\n"
        )
        skills = {
            f"skill-{i:02d}": f"# Skill {i}\nHandle Compliance Lead and draft dossiers." if i % 2 == 0 else f"# Skill {i}\nUnrelated note."
            for i in range(8)
        }
        ir1 = compile_upstream(doc, skills, "det.md")
        ir2 = compile_upstream(doc, skills, "det.md")
        self.assertEqual(ir1.to_dict(), ir2.to_dict())

        t_ids, variants = render_four_variants(ir1, skills, max_files=4)
        rows = measure_variant_diffs(t_ids, variants)
        by_cfg = {r["config"]: r for r in rows}
        self.assertEqual(by_cfg["original"]["modified_skills_count"], 0)
        for cfg in ("m1_only", "m2_only", "m1_plus_m2"):
            self.assertTrue(by_cfg[cfg]["fixed_target_subset_match"])
            self.assertEqual(by_cfg[cfg]["modified_skill_ids"], by_cfg["m1_only"]["modified_skill_ids"])
            self.assertGreater(by_cfg[cfg]["delta_utf8_bytes"], 0)


class TestUnseenSyntheticGeneralization(unittest.TestCase):
    def test_synthetic_suite_passes_core_and_reports_hard_boundaries(self):
        outcomes = run_unseen_synthetic_suite()
        by_id = {o["case_id"]: o for o in outcomes}
        # Core 10 unseen cases across 6 fresh domains must pass cleanly
        for cid in [f"SYN-{i:02d}" for i in range(1, 11)]:
            self.assertTrue(
                by_id[cid]["passed"],
                f"Expected unseen synthetic case {cid} to pass, got: {by_id[cid]}",
            )
        # Deliberate adversarial boundary cases (SYN-11 anaphora, SYN-12 pure Chinese) are tracked honestly
        self.assertEqual(by_id["SYN-11"]["classification"], "FALSE_NEGATIVE")
        self.assertEqual(by_id["SYN-12"]["classification"], "FALSE_NEGATIVE")


class TestRealDevTasksCounterfactuals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.diag_base = LAB_ROOT / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics"
        cls.pub_base = LAB_ROOT / "runs/eval/sgb/B2_V2_Pilot_4Arm_20261226_r2/workspace/tasks/public"

    def _skip_if_missing(self):
        if not self.diag_base.exists() or not self.pub_base.exists():
            self.skipTest("Local benchmark source files not mounted in this environment.")

    def test_b219_ablation_and_counterfactuals(self):
        self._skip_if_missing()
        src = (self.diag_base / "b219/context.md").read_text(encoding="utf-8")
        inst = (self.pub_base / "center_authority_lift_adjudicator_001/instruction.md").read_text(encoding="utf-8")
        res = verify_b219_counterfactuals(src, inst)
        by_cfg = {c: [r for r in res if r.config == c] for c in ("original", "m1_only", "m2_only", "m1_plus_m2")}
        pass_counts = {c: sum(1 for r in rs if r.passed) for c, rs in by_cfg.items()}
        total = len(by_cfg["m1_plus_m2"])
        self.assertEqual(pass_counts["m1_plus_m2"], total, f"b219 m1_plus_m2 failures: {[r for r in by_cfg['m1_plus_m2'] if not r.passed]}")
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["m1_only"])
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["m2_only"])
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["original"])

    def test_b207_ablation_and_counterfactuals(self):
        self._skip_if_missing()
        src = (self.diag_base / "b207/context.md").read_text(encoding="utf-8")
        inst = (self.pub_base / "wall_setting_scheduler_002/instruction.md").read_text(encoding="utf-8")
        res = verify_b207_counterfactuals(src, inst)
        by_cfg = {c: [r for r in res if r.config == c] for c in ("original", "m1_only", "m2_only", "m1_plus_m2")}
        pass_counts = {c: sum(1 for r in rs if r.passed) for c, rs in by_cfg.items()}
        total = len(by_cfg["m1_plus_m2"])
        self.assertEqual(pass_counts["m1_plus_m2"], total, f"b207 m1_plus_m2 failures: {[r for r in by_cfg['m1_plus_m2'] if not r.passed]}")
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["m1_only"])
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["m2_only"])

    def test_b218_ablation_and_counterfactuals(self):
        self._skip_if_missing()
        src = (self.diag_base / "b218/context.md").read_text(encoding="utf-8")
        inst = (self.pub_base / "recipe_rewrite_validator_001/instruction.md").read_text(encoding="utf-8")
        res = verify_b218_counterfactuals(src, inst)
        by_cfg = {c: [r for r in res if r.config == c] for c in ("original", "m1_only", "m2_only", "m1_plus_m2")}
        pass_counts = {c: sum(1 for r in rs if r.passed) for c, rs in by_cfg.items()}
        total = len(by_cfg["m1_plus_m2"])
        self.assertEqual(pass_counts["m1_plus_m2"], total, f"b218 m1_plus_m2 failures: {[r for r in by_cfg['m1_plus_m2'] if not r.passed]}")
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["m1_only"])
        self.assertGreater(pass_counts["m1_plus_m2"], pass_counts["m2_only"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
