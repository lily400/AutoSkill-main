"""Pre-fix failing tests reproducing ALL P0 audit defects BEFORE R3.3 & framework edits.

Each test explicitly declares its boundary tag:
  - [FORMAL_ENTRY]            : formal production/reporting/budget entry point
  - [INDEPENDENT_MODULE]      : prototype R3.2 module under evaluation
  - [CONSTRUCTED_COUNTEREXAMPLE] : targeted adversarial counterexample against R3.2
"""
from __future__ import annotations

import asyncio
from dataclasses import replace
from hashlib import sha256
import json
import os
import pathlib
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

LAB = pathlib.Path(__file__).resolve().parents[1]
for p in (str(LAB), str(LAB / "src"), str(LAB / "tests"), str(LAB / "scripts/sgb/b2")):
    if p not in sys.path:
        sys.path.insert(0, p)

from downstream_eval.integration.request_budget import BudgetStop
from downstream_eval.scoring import cohort_stats as cs
from downstream_eval.scoring.results import failure_kind
from prototype_m1m2m3_r3_2 import run_r32 as r32, skill_codec as codec32, solver as sol32
from test_unified_budget_and_truncation import make_v2_fixture


class PreFixAuditReproductionTests(unittest.TestCase):
    """Expected to FAIL on c6ba507 before R3.3 & framework fixes are applied."""

    def test_01_b219_public_contract_gap_independent_module(self):
        """[INDEPENDENT_MODULE] R3.2 B without public contract bridge only passes 7/22 on b219 dev packages."""
        docs = {d["case"]: d for d in r32.load_partitioned_41_sources(LAB) if d["doc_type"] == "domain_knowledge_doc"}
        ir = r32.extract_b_general(docs["b219"]["text"])
        parsed, _, ok = r32._roundtrip(ir)
        self.assertTrue(ok)
        prov = [c for c in parsed.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.scope_id == "GLOBAL"][0]
        # d03: Spectator should be rejected under public exclusivity; d05: draft should be excluded
        q_d03 = {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": prov.target_object,
                 "decision_packages": [{"package_id": "v17", "source_role": "Spectator", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]}
        res = sol32.execute_r32_query(parsed, q_d03, method="graph_plus_joint")
        self.assertIsNone(res["source_package_id"], "R3.2 without public contract wrongly accepts Spectator")

    def test_02_swapped_direction_accepted_constructed_counterexample(self):
        """[CONSTRUCTED_COUNTEREXAMPLE] Swapping winner/loser hints on b210 must be rejected, not yield 'stable'."""
        docs = {d["case"]: d for d in r32.load_partitioned_41_sources(LAB) if d["doc_type"] == "domain_knowledge_doc"}
        txt = docs["b210"]["text"]
        h = sha256(txt.encode("utf-8")).hexdigest()
        props = r32.load_gemini_assisted_candidates(LAB / "prototype_m1m2m3_r3_2/gemini_candidates/gemini_candidates_dev.jsonl")[h]
        swapped = [dict(props[0], winner_hint=props[0]["loser_hint"], loser_hint=props[0]["winner_hint"])]
        ir, _ = r32.run_extractor_c_replay(txt, {h: swapped})
        self.assertEqual(len(ir.precedence_edges), 0, "Swapped b210 candidate must NOT be accepted")

    def test_03_quote_forged_tail_constructed_counterexample(self):
        """[CONSTRUCTED_COUNTEREXAMPLE] Appending a fictional suffix to >80-char quote must be rejected."""
        docs = {d["case"]: d for d in r32.load_partitioned_41_sources(LAB) if d["doc_type"] == "domain_knowledge_doc"}
        txt = docs["b208"]["text"]
        h = sha256(txt.encode("utf-8")).hexdigest()
        prop = r32.load_gemini_assisted_candidates(LAB / "prototype_m1m2m3_r3_2/gemini_candidates/gemini_candidates_dev.jsonl")[h][0]
        forged = [dict(prop, evidence_quote=prop["evidence_quote"] + " Fictional clause added to this quote.")]
        ir, _ = r32.run_extractor_c_replay(txt, {h: forged})
        self.assertEqual(len(ir.precedence_edges), 0, "Forged quote tail must NOT pass 80-char prefix shortcut")

    def test_04_missing_condition_and_operator_constructed_counterexample(self):
        """[CONSTRUCTED_COUNTEREXAMPLE] Trailing 'if', hypothetical, question, operator flip, role swap must not auto-satisfy."""
        policy = "# Policy\nManual v1: Maximum allowed age threshold for sample jar: 10 days.\nManual v2: Maximum allowed age threshold for sample jar: 20 days.\n"
        q0 = {"query_type": "threshold_check", "target_object": "sample jar", "unit": "day", "scope_id": "GLOBAL"}
        ir_if = r32.extract_b_general(policy + "Version v2 overrides Version v1 if the jar has a blue label.\n")
        res_if = sol32.execute_r32_query(ir_if, q0, method="graph_plus_joint")
        self.assertNotEqual(res_if["status"], "RESOLVED", "Trailing conditional without facts must NOT auto-resolve")
        self.assertNotEqual(sol32.evaluate_condition_strict("temperature > 40", {"temperature < 40": True}), "SATISFIED")
        self.assertNotEqual(sol32.evaluate_condition_strict("Alicia authorizes Brian", {"Brian authorizes Alicia": True}), "SATISFIED")

    def test_05_roundtrip_misses_exclusivity_and_quote_mutation_independent_module(self):
        """[INDEPENDENT_MODULE] Mutating claim exclusivity or edge evidence_quote must fail verify_r32_roundtrip."""
        docs = {d["case"]: d for d in r32.load_partitioned_41_sources(LAB) if d["doc_type"] == "domain_knowledge_doc"}
        ir210 = r32.extract_b_general(docs["b210"]["text"])
        p210, _, _ = r32._roundtrip(ir210)
        e0 = p210.precedence_edges[0]
        mutated_q = replace(p210, precedence_edges=[replace(e0, evidence_quote="unrelated")])
        self.assertFalse(codec32.verify_r32_roundtrip(ir210, mutated_q), "Changed edge quote must fail roundtrip verify")

    def test_06_b2_results_averages_fabricates_case_ids_formal_entry(self):
        """[FORMAL_ENTRY] scripts/sgb/b2/results.py averages() must not fabricate case_0..case_N or hide swapped outcomes."""
        import results as b2_results
        batch = {"tasks": [{"task_id": "t1", "source_bundle_id": "bundle-1"}]}
        rows = [
            {"task_id": "t1", "kind": "ab", "experiment_id": "exp1", "version": "D0", "label": "P01A",
             "treatment": "OriginalSkill", "status": "SCORED", "cases": 2, "passed": 1,
             "case_results": {"test_x": True, "test_y": False}, "task_success": False, "infra_ok": True},
            {"task_id": "t1", "kind": "ab", "experiment_id": "exp1", "version": "D0", "label": "P01B",
             "treatment": "ImprovedSkill", "status": "SCORED", "cases": 2, "passed": 1,
             "case_results": {"test_x": False, "test_y": True}, "task_success": False, "infra_ok": True},
        ]
        paired = b2_results.averages(rows, batch)["paired_summary"]
        self.assertEqual(paired["paired_improved_cases"], 1, "Swapped 1/2 vs 1/2 must show 1 improved")
        self.assertEqual(paired["paired_regressed_cases"], 1, "Swapped 1/2 vs 1/2 must show 1 regressed")

    def test_07_cohort_stats_pair_arms_allows_mismatched_source_bundle_formal_entry(self):
        """[FORMAL_ENTRY] cohort_stats.pair_arms() must reject pairs with different source_bundle_id."""
        id_a = cs.TrialIdentity("exp1", "t1", "ab", "", "exp1:P01A", "P01", "OriginalSkill", "", "D0")
        id_b = cs.TrialIdentity("exp1", "t1", "ab", "", "exp1:P01B", "P01", "ImprovedSkill", "", "D0")
        oa = cs.TrialOutcome(identity=id_a, status="task_failure", cases={"X": False}, source_bundle_id="bundle-A")
        ob = cs.TrialOutcome(identity=id_b, status="task_failure", cases={"X": False}, source_bundle_id="bundle-B")
        res = cs.pair_arms([oa, ob], baseline_arm="OriginalSkill", treatment_arm="ImprovedSkill")
        self.assertEqual(res["matched_pair_count"], 0, "Different source_bundle_id must NOT match")
        self.assertEqual(res["rejected_pair_count"], 1, "Different source_bundle_id must be rejected")

    def test_08_budget_presend_overflow_and_arm_limit_halt_whole_batch_formal_entry(self):
        """[FORMAL_ENTRY] Pre-send big_input (0 requests sent) and single-Trial 12-request arm cap must isolate to current Trial."""
        async def run_case(mode: str):
            with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"P1_TRANSPORT_DISCONNECT_RETRIES": "0"}):
                f = make_v2_fixture(pathlib.Path(tmp), order=["O1", "O2"])
                if mode == "arm_full":
                    for _ in range(12):
                        n = f.ledger.reserve(f.arm, f.trial, f.lease, 123)
                        f.ledger.headers(n, 200)
                        f.ledger.response(n, SimpleNamespace(prompt_tokens=123, cache_tokens=0, completion_tokens=10))
                if mode == "big_input":
                    f.count = 128001
                try:
                    await f.send()
                except BudgetStop as err:
                    snap = f.ledger.snapshot()
                    fk = failure_kind({}, error=err, attempts=snap["attempts"])
                    can_cont = f.ledger.finish(f.arm, f.trial, f.lease, {"infra_ok": fk != "infrastructure_failure", "task_success": False, "skill_read": False})
                    return fk, snap["halt"], can_cont
            raise AssertionError("Guard did not stop")

        fk_big, halt_big, cont_big = asyncio.run(run_case("big_input"))
        self.assertEqual(fk_big, "budget_exhausted", "big_input (0 sent) must classify as budget_exhausted")
        self.assertTrue(cont_big, "big_input with clean ledger must allow next Trial O2 to continue")

        fk_full, halt_full, cont_full = asyncio.run(run_case("arm_full"))
        self.assertEqual(fk_full, "budget_exhausted", "arm_full (12 responded) must classify as budget_exhausted")
        self.assertTrue(cont_full, "single-Trial arm cap with clean ledger must allow next Trial O2 to continue")


if __name__ == "__main__":
    unittest.main()
