"""Automated R3.1 Unit, Anti-Hardcoding, Arm-Blindness, Adversarial & Joint-Solver Tests."""
from __future__ import annotations

import inspect
import pathlib
import sys
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r3_1 import extractor, skill_codec, solver
from prototype_m1m2m3_r3_1.run_r31 import run_adversarial_and_joint_suite

CORE_FILES = ["schema.py", "extractor.py", "skill_codec.py", "solver.py"]
FORBIDDEN_LITERALS = [
    "b207", "b208", "b210", "b217", "b218", "b219",
    "Anglophone", "40%", "50%", "uncertainty_status", "Ivan Petrescu", "TEMP CLEAR",
    "Station Clerk", "City Registrar", "Travel Permit", "sample jar", "cargo box", "blue label",
]


class TestR31PurityAndSolver(unittest.TestCase):
    def test_zero_arm_or_task_params(self):
        for fn in (solver.execute_r31_query, skill_codec.parse_r31_skillbank):
            params = set(inspect.signature(fn).parameters.keys())
            self.assertTrue(params.isdisjoint({"config", "arm", "arm_mode", "task_id", "source_text"}))

    def test_zero_task_or_example_hardcoding_in_core_modules(self):
        pkg = pathlib.Path(__file__).resolve().parents[1]
        for fname in CORE_FILES:
            low = (pkg / fname).read_text(encoding="utf-8").lower()
            for lit in FORBIDDEN_LITERALS:
                self.assertNotIn(lit.lower(), low, f"Forbidden literal {lit!r} in {fname}")

    def test_adversarial_graph_and_joint_progression(self):
        rows = run_adversarial_and_joint_suite()
        by_m = {m: [r for r in rows if r["method"] == m] for m in solver.METHODS}
        p_local = sum(r["passed"] for r in by_m["local_direct"])
        p_graph = sum(r["passed"] for r in by_m["graph_multihop_cycle"])
        p_joint = sum(r["passed"] for r in by_m["graph_plus_joint"])
        # Shared strict validation means local_direct ALREADY passes all adversarial/scope/denial/condition/R3-11 tests!
        self.assertGreaterEqual(p_local, 12)
        # graph_multihop_cycle strictly improves over local_direct on withdrawn-bridge + cycle
        self.assertGreater(p_graph, p_local)
        # graph_plus_joint strictly improves over graph_multihop_cycle on true joint unique/inconsistency/completeness!
        self.assertGreater(p_joint, p_graph)
        self.assertEqual(p_joint, len(by_m["graph_plus_joint"]), f"Failures in graph_plus_joint: {[r for r in by_m['graph_plus_joint'] if not r['passed']]}")

    def test_unstructured_prose_returns_not_consumable(self):
        parsed = skill_codec.parse_r31_skillbank({"s1": "# Plain Chinese Skill\n只是一段自然语言描述。"})
        self.assertFalse(parsed.consumable)
        out = solver.execute_r31_query(parsed, {"query_type": "threshold_check", "target_object": "x", "unit": "day"}, method="graph_plus_joint")
        self.assertEqual(out["status"], "NOT_CONSUMABLE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
