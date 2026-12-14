"""Offline tests for B2 repair qualification policy; no model or network calls."""
from pathlib import Path
import sys
import unittest

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB / "scripts/sgb/b2"))
from repair_policy import repair_policy


class RepairPolicyTests(unittest.TestCase):
    def test_A_requires_joint_repair(self):
        self.assertEqual(repair_policy("A"), {"mode": "JOINT", "minimum_accepted": 2})

    def test_B_allows_exactly_one_recoverable_defect(self):
        self.assertEqual(repair_policy("B"), {"mode": "SINGLE_DEFECT", "minimum_accepted": 1})

    def test_C_D_E_and_unrun_are_not_auto_repaired(self):
        for qualification in ("C", "D", "E", "NOT_RUN"):
            with self.subTest(qualification=qualification):
                with self.assertRaises(ValueError):
                    repair_policy(qualification)


if __name__ == "__main__":
    unittest.main()
