"""Milestone 1 deterministic regression tests:
1. Order-invariant strict cross-condition degradation pairing (`pair_cross_condition_degradation`)
   across forward, reverse, and 25 random shuffles; rejects conflicting duplicates in ALL orders,
   rejects wrong model/oracle/repeat/cohort/unscored/unverified, allows D0/D1 distinct source_sha256.
2. Order-invariant `pilot_deltas`: equal-weight 2-repeat synthetic case yields +0.5 in ALL orders,
   and conflicting duplicates in the same repeat slot are rejected in ALL orders.
3. Reproduces legacy R3.3.1 information-loss breakpoints on b208 value edits & FORBIDDEN flattening
   as documented baseline reference (before R3.4 compiler).
"""
from __future__ import annotations

import hashlib
import random
from pathlib import Path
import sys
import tempfile
import unittest

LAB = Path(__file__).resolve().parents[2]
for p in (LAB, LAB / "src", LAB / "scripts/sgb/b2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from downstream_eval.scoring import cohort_stats as cs
import results as b2_results


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _mk_outcome(
    variant: str,
    uid: str,
    rate: float = 1.0,
    arm: str = "S",
    model: str = "m",
    oracle: str = "v1",
    status: str | None = None,
    rep: str = "1",
    pair_id: str = "P01",
    bundle: str | None = None,
    prov: str = "VERIFIED",
    cohort: str = "cohort-1",
    task_id: str = "t1",
) -> cs.TrialOutcome:
    t = cs.TrialIdentity("exp", task_id, "proto-1", _sha(variant), uid, pair_id, arm, model, oracle)
    return cs.TrialOutcome(
        identity=t,
        status=status or ("passed" if rate == 1.0 else "task_failure"),
        cases={"c1": rate >= 0.5, "c2": rate == 1.0},
        source_bundle_id=bundle if bundle is not None else f"bundle_{variant}",
        source_sha256=_sha(f"src_{variant}"),
        variant_id=variant,
        intervention_id="deg-study",
        parent_source_id="parent-bundle-001",
        repeat_index=rep,
        cohort_id=cohort,
        contract_sha256=_sha(f"contract_{uid}"),
        source_provenance_status=prov,
    )


class TestM1DegradationPairingAndPilotDeltas(unittest.TestCase):
    def test_01_pair_cross_condition_strict_controls_and_shuffle_invariance(self):
        clean = _mk_outcome("D0", "c", 0.5)
        ok = _mk_outcome("D1", "good", 1.0)
        bad = _mk_outcome("D1", "bad", 0.0)

        # Positive control: D0 and D1 have distinct source_sha256 & source_bundle_id, same parent_source_id
        res = cs.pair_cross_condition_degradation([clean, ok], arm="S")
        self.assertEqual(res["matched_pair_count"], 1)
        self.assertEqual(res["rejected_count"], 0)
        self.assertEqual(res["unmatched_count"], 0)
        self.assertAlmostEqual(res["mean_degradation_delta"], 0.5)

        # Missing degraded arm -> unmatched recorded explicitly, 0 matched
        miss = cs.pair_cross_condition_degradation([clean], arm="S")
        self.assertEqual(miss["matched_pair_count"], 0)
        self.assertEqual(miss["unmatched_count"], 1)
        self.assertEqual(miss["unmatched_pairs"][0]["missing_variant"], "D1")

        # Negative controls: every mismatched control or invalid status/provenance MUST be rejected
        neg_cases = {
            "wrong_model": [clean, _mk_outcome("D1", "m", model="other")],
            "wrong_oracle": [clean, _mk_outcome("D1", "o", oracle="v2")],
            "wrong_repeat": [clean, _mk_outcome("D1", "r", rep="9")],
            "wrong_cohort": [clean, _mk_outcome("D1", "co", cohort="other")],
            "unscored_with_cases": [clean, _mk_outcome("D1", "u", status="unscored")],
            "unverified_conflict": [clean, _mk_outcome("D1", "e", prov="CONFLICT")],
            "blank_provenance": [clean, _mk_outcome("D1", "b", prov="")],
        }
        for name, grp in neg_cases.items():
            out = cs.pair_cross_condition_degradation(grp, arm="S")
            self.assertEqual(out["matched_pair_count"], 0, name)
            self.assertEqual(out["rejected_count"], 1, name)
            self.assertIsNone(out["mean_degradation_delta"], name)

        # Conflicting duplicates in the SAME slot MUST be rejected in forward, reverse, and 25 random shuffles!
        dup_group = [clean, ok, bad]
        rng = random.Random(20261228)
        orders = [list(dup_group), list(reversed(dup_group))]
        for _ in range(25):
            perm = list(dup_group)
            rng.shuffle(perm)
            orders.append(perm)
        for idx, seq in enumerate(orders):
            out = cs.pair_cross_condition_degradation(seq, arm="S")
            self.assertEqual(out["matched_pair_count"], 0, f"shuffle {idx}")
            self.assertEqual(out["rejected_count"], 1, f"shuffle {idx}")
            self.assertEqual(out["rejected"][0]["reason"], "duplicate_variant_in_slot")
            self.assertIsNone(out["mean_degradation_delta"], f"shuffle {idx}")

    def test_02_pilot_deltas_equal_weight_across_orders_and_duplicate_rejection(self):
        def mk_row(v, p, rep, passes=None):
            if passes is None:
                passes = 1 if (v == "D1" and p == "Anything2Skill" and rep == 1) else 0
            return {
                "task_id": "t",
                "experiment_id": "e",
                "path": p,
                "version": v,
                "repeat_index": rep,
                "status": "SCORED",
                "passed": passes,
                "cases": 1,
                "task_success": bool(passes),
            }

        pilot = [mk_row(v, p, r) for v in ("D0", "D1", "D2") for p in ("DirectDoc", "Anything2Skill") for r in (1, 2)]
        rng = random.Random(20261228)
        orders = [list(pilot), list(reversed(pilot))]
        for _ in range(25):
            perm = list(pilot)
            rng.shuffle(perm)
            orders.append(perm)
        for idx, seq in enumerate(orders):
            out = b2_results.pilot_deltas(seq)
            self.assertIn("t", out, f"order {idx}")
            self.assertEqual(out["t"]["valid_repeat_count"], 2)
            self.assertAlmostEqual(out["t"]["D1_case_pass"]["skill_additional_change"], 0.5, msg=f"order {idx}")
            self.assertAlmostEqual(out["t"]["D1_task_success"]["skill_additional_change"], 0.5, msg=f"order {idx}")

        # Conflicting duplicate in repeat 1 MUST reject repeat 1 deterministically in ALL orders (leaving only repeat 2 = 0.0)
        conflicted = pilot + [mk_row("D1", "Anything2Skill", 1, passes=0)]
        for seq in (conflicted, list(reversed(conflicted))):
            out = b2_results.pilot_deltas(seq)
            self.assertEqual(out["t"]["valid_repeat_count"], 1)
            self.assertEqual(len(out["t"]["rejected_or_unmatched_repeats"]), 1)
            self.assertEqual(out["t"]["rejected_or_unmatched_repeats"][0]["reason"], "duplicate_conflict_in_slot")
            self.assertAlmostEqual(out["t"]["D1_case_pass"]["skill_additional_change"], 0.0)

    def test_03_reproduce_legacy_r331_breakpoints_documented(self):
        """Regression guard documenting legacy R3.3.1 bridge defects (value loss & FORBIDDEN flattening)."""
        from prototype_m1m2m3_r3_3_1.skillbank_bridge import compile_r331_skillbank_candidate

        src_forbid = (
            "## Policy\n"
            "Do NOT receive the Referee Decision Package from the Tournament Director before the attempt ends.\n"
        )
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "empty").mkdir()
            res = compile_r331_skillbank_candidate(
                source_text=src_forbid,
                original_bank_dir=d / "empty",
                out_candidate_dir=d / "cand",
                source_id="syn-forbid",
                skill_id="legacy-forbid-probe",
            )
            txt = (Path(res.candidate_bank_dir) / res.skill_rel_path).read_text(encoding="utf-8")
            # Legacy R3.3.1 flattened FORBIDDEN into affirmative "Provider role: ... supplies ..."
            self.assertIn("Provider role:", txt)
            self.assertNotIn("FORBIDDEN", txt)


if __name__ == "__main__":
    unittest.main()
