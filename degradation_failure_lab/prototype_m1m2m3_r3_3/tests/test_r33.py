"""R3.3 Comprehensive Offline Unit, Adversarial, Mutation, Anti-Hardcoding & Formal-Entry Integration Tests."""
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

LAB = pathlib.Path(__file__).resolve().parents[2]
for p in (str(LAB), str(LAB / "src"), str(LAB / "tests"), str(LAB / "scripts/sgb/b2")):
    if p not in sys.path:
        sys.path.insert(0, p)

from downstream_eval.integration.request_budget import BudgetStop
from downstream_eval.scoring import cohort_stats as cs
from downstream_eval.scoring.results import failure_kind
from prototype_m1m2m3_r3_3.condition_eval import evaluate_condition_structured, extract_condition_and_mode, is_non_assertive_sentence
from prototype_m1m2m3_r3_3.contract_bridge import parse_public_contract_r33
from prototype_m1m2m3_r3_3.extractor_adapters import load_gemini_proposals, run_extractor_c_under_r33
from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33
from prototype_m1m2m3_r3_3.normalize import preprocess_soft_wraps_general
from prototype_m1m2m3_r3_3.schema import EvidenceIndexEntry, RelationCandidate
from prototype_m1m2m3_r3_3.skill_codec import (
    parse_r33_skillbank,
    render_r33_markdown,
    verify_r33_roundtrip,
    verify_r33_roundtrip_detailed,
)
from prototype_m1m2m3_r3_3.solver import METHODS, execute_r33_query
from prototype_m1m2m3_r3_3.verifier import verify_candidates_r33
from test_unified_budget_and_truncation import make_v2_fixture


def _rt(ir):
    md = "# Skill\n" + render_r33_markdown(ir)
    parsed = parse_r33_skillbank({"s": md}, evidence_index=ir.evidence_index)
    ok, errs = verify_r33_roundtrip_detailed(ir, parsed)
    if not ok:
        raise AssertionError(f"R3.3 roundtrip failed: {errs}")
    return parsed, md


class TestR33VerifierConditionsCodec(unittest.TestCase):
    def test_01_condition_operators_roles_items_order_invariance_and_unless(self):
        # Comparison operators
        self.assertEqual(evaluate_condition_structured("temperature > 40", {"temperature < 40": True}), "UNSATISFIED")
        self.assertEqual(evaluate_condition_structured("temperature > 40", {"temperature > 40": True}), "SATISFIED")
        self.assertEqual(evaluate_condition_structured("temperature > 40", {"temperature >= 45": True}), "SATISFIED")
        self.assertEqual(evaluate_condition_structured("temperature > 40", {"temperature <= 30": True}), "UNSATISFIED")
        # Ordered relational arguments (swapping subject/object MUST NOT satisfy!)
        self.assertEqual(evaluate_condition_structured("PersonA authorizes PersonB", {"PersonB authorizes PersonA": True}), "MISSING")
        self.assertEqual(evaluate_condition_structured("PersonA authorizes PersonB", {"PersonA authorizes PersonB": True}), "SATISFIED")
        # Logical and vs or
        self.assertEqual(evaluate_condition_structured("green and white", {"green or white": True}), "MISSING")
        self.assertEqual(evaluate_condition_structured("green and white", {"green": True, "white": True}), "SATISFIED")
        # Subject/item mismatch rejection
        self.assertEqual(
            evaluate_condition_structured("the jar has a crimson tag", {"cargo box has a crimson tag": True}, target_object="sample jar"),
            "MISSING",
        )
        self.assertEqual(
            evaluate_condition_structured("the jar has a crimson tag", {"crimson tag": True}, target_object="sample jar"),
            "SATISFIED",
        )
        # Order-independent contradiction detection!
        c1 = evaluate_condition_structured(
            "the jar has a crimson tag",
            {"bright crimson tag": True, "bright crimson tag attached": False},
            target_object="sample jar",
        )
        c2 = evaluate_condition_structured(
            "the jar has a crimson tag",
            {"bright crimson tag attached": False, "bright crimson tag": True},
            target_object="sample jar",
        )
        self.assertEqual(c1, "CONTRADICTORY")
        self.assertEqual(c2, "CONTRADICTORY")

        # Trailing if / unless / only when + hypothetical / question modality rejection!
        policy = "# Policy\nManual v1: Maximum allowed age threshold for sample tube: 10 days.\nManual v2: Maximum allowed age threshold for sample tube: 20 days.\n"
        q = {"query_type": "threshold_check", "target_object": "sample tube", "unit": "day", "scope_id": "GLOBAL"}
        for clause in (
            "Version v2 overrides Version v1 if the tube has a green cap.",
            "Version v2 overrides Version v1 unless the tube has a green cap.",
            "Version v2 overrides Version v1 only when the tube has a green cap.",
            "Suppose Version v2 overrides Version v1.",
            "Does Version v2 override Version v1?",
        ):
            parsed, _ = _rt(extract_b_r33(policy + clause + "\n"))
            res = execute_r33_query(parsed, q, method="graph_plus_joint")
            self.assertNotEqual(res["status"], "RESOLVED", f"Clause {clause!r} must NOT auto-resolve without facts!")

        # UNLESS guard activates ONLY when condition is explicitly False, stays CONFLICT when True!
        p_unless, _ = _rt(extract_b_r33(policy + "Version v2 overrides Version v1 unless the tube has a green cap.\n"))
        self.assertEqual(execute_r33_query(p_unless, {**q, "conditions": {"green cap": False}})["value"], "20.0")
        self.assertEqual(execute_r33_query(p_unless, {**q, "conditions": {"green cap": True}})["status"], "CONFLICT")
        self.assertEqual(execute_r33_query(p_unless, q)["status"], "UNKNOWN")

    def test_02_verifier_rejects_swapped_direction_forged_tail_and_fake_endpoints(self):
        src = (
            "# Policy\n"
            "Manual v1: Maximum allowed age threshold for sample tube: 10 days.\n"
            "Manual v2: Maximum allowed age threshold for sample tube: 20 days.\n"
            "Version v2 explicitly supersedes Version v1 across all active batches for the facility audit cycle.\n"
        )
        ir = extract_b_r33(src)
        self.assertEqual(len(ir.precedence_edges), 1)
        q_full = "Version v2 explicitly supersedes Version v1 across all active batches for the facility audit cycle."
        assert len(q_full) > 80

        bad = [
            # Swapped winner/loser
            RelationCandidate("S1", "POLICY_OVERRIDE", "GLOBAL", "any", "v1", "v2", "AFFIRMATIVE", None, "NONE", None, None, q_full, 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # Forged tail on >80-char quote
            RelationCandidate("S2", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", None, "NONE", None, None, q_full + " Fictional tail.", 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # Fake winner endpoint
            RelationCandidate("S3", "POLICY_OVERRIDE", "GLOBAL", "any", "99999", "v1", "AFFIRMATIVE", None, "NONE", None, None, q_full, 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # Fake loser endpoint
            RelationCandidate("S4", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "NO_GROUND_QUUX", "AFFIRMATIVE", None, "NONE", None, None, q_full, 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # Wrong scope
            RelationCandidate("S5", "POLICY_OVERRIDE", "Q9999", "any", "v2", "v1", "AFFIRMATIVE", None, "NONE", None, None, q_full, 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
        ]
        exec_e, _, funnel, _ = verify_candidates_r33(src, ir.claims, bad)
        self.assertEqual(len(exec_e), 0)
        by_id = {f.candidate_id: f for f in funnel}
        self.assertEqual(by_id["S1"].reason, "DIRECTION_REVERSED")
        self.assertEqual(by_id["S2"].reason, "UNGROUNDED_EVIDENCE")
        self.assertEqual(by_id["S3"].disposition, "UNBOUND_MENTION")
        self.assertEqual(by_id["S4"].disposition, "UNBOUND_MENTION")
        self.assertEqual(by_id["S5"].reason, "SCOPE_MISMATCH")

    def test_03_cross_field_draft_invalidation_checks_condition_first(self):
        src = (
            "## Question 5\n[Artifacts]\n"
            "Artifact 3 — Budget Memo (Treasury)\n"
            "- Settlement weights: USD 0.50, EUR 0.30\n"
            "- Note: Remaining currency pending later.\n\n"
            "Artifact 8 — Contracts Draft (Earlier Version)\n"
            '- Payment currency: "USD only" (superseded by Treasury per Legal)\n'
        )
        ir = extract_b_r33(src)
        self.assertEqual(len(ir.precedence_edges), 1)
        # Attach explicit condition 'board approved' to the cross-field invalidation edge
        e0 = ir.precedence_edges[0]
        guarded = replace(ir, precedence_edges=[replace(e0, condition="board approved", condition_mode="IF")])
        parsed, _ = _rt(guarded)
        q = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "payment_currency", "unit": "none", "scope_id": "Q5"}
        r_false = execute_r33_query(parsed, {**q, "conditions": {"board approved": False}})
        r_true = execute_r33_query(parsed, {**q, "conditions": {"board approved": True}})
        r_miss = execute_r33_query(parsed, q)
        self.assertEqual((r_false["status"], r_false["value"], len(r_false["edges_used"])), ("RESOLVED", "USD only", 0))
        self.assertEqual((r_true["status"], r_true["value"], len(r_true["edges_used"])), ("UNKNOWN", None, 1))
        self.assertEqual((r_miss["status"], len(r_miss["edges_used"])), ("UNKNOWN", 0))

    def test_04_exhaustive_roundtrip_field_mutations_and_duplicate_ids(self):
        src = (
            "# Policy\n"
            "Only the Station Clerk issues the Entry Pass.\n"
            "Manual v1: Maximum allowed age threshold for sample tube: 10 days.\n"
            "Manual v2: Maximum allowed age threshold for sample tube: 20 days.\n"
            "Version v2 overrides Version v1.\n"
        )
        ir = extract_b_r33(src)
        parsed, _ = _rt(ir)
        # Positive control passes
        self.assertTrue(verify_r33_roundtrip(ir, parsed))
        # All claims have recoverable quotes via external evidence index
        self.assertEqual(sum(bool(c.quote) for c in parsed.claims), len(ir.claims))
        self.assertGreater(len(parsed.claims), 0)

        # Mutation 1: exclusivity flip
        c0 = parsed.claims[0]
        m_excl = replace(parsed, claims=[replace(c0, exclusivity="UNSPECIFIED" if c0.exclusivity == "EXPLICIT_ONLY" else "EXPLICIT_ONLY"), *parsed.claims[1:]])
        self.assertFalse(verify_r33_roundtrip(ir, m_excl))
        # Mutation 2: edge quote tampered
        e0 = parsed.precedence_edges[0]
        m_quote = replace(parsed, precedence_edges=[replace(e0, evidence_quote="unrelated text")])
        self.assertFalse(verify_r33_roundtrip(ir, m_quote))
        # Mutation 3: duplicate claim UID
        m_dup = replace(parsed, claims=[*parsed.claims, c0])
        ok_dup, errs_dup = verify_r33_roundtrip_detailed(ir, m_dup)
        self.assertFalse(ok_dup)
        self.assertIn("DUPLICATE_CLAIM_ID", errs_dup)
        # Mutation 4: missing external evidence index entry
        bad_idx = dict(parsed.evidence_index)
        bad_idx.pop(c0.uid)
        m_idx = replace(parsed, evidence_index=bad_idx)
        self.assertFalse(verify_r33_roundtrip(ir, m_idx))

    def test_05_public_contract_bridge_role_rename_ties_and_cross_object(self):
        src = (
            "# System Context\n"
            "Receive the official verification package from the Review Coordinator.\n"
        )
        contract = (
            "A package is eligible only when issued by the designated issuer.\n"
            "Ignore packages with status preliminary, draft, or corrupt.\n"
            "Apply eligibility filtering before considering supersedes.\n"
        )
        ir = extract_b_r33(src)
        parsed, _ = _rt(ir)
        pc = parse_public_contract_r33(contract)

        # Automatic target_object inference + role rename works!
        q_ok = {
            "query_type": "package_selection", "scope_id": "GLOBAL",
            "decision_packages": [
                {"package_id": "p1", "source_role": "Review Coordinator", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                {"package_id": "p2", "source_role": "Review Coordinator", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}, "supersedes": "p1"},
            ],
        }
        r1 = execute_r33_query(parsed, q_ok, public_contract=pc)
        self.assertEqual(r1["source_package_id"], "p1")
        self.assertTrue(r1["target_object_source"].startswith("AUTO:"))

        # Order-independent tie detection on two unrelated eligible packages!
        pkg_a = {"package_id": "p1", "source_role": "Review Coordinator", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}
        pkg_b = {"package_id": "p2", "source_role": "Review Coordinator", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}
        t12 = execute_r33_query(parsed, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": [pkg_a, pkg_b]}, public_contract=pc)
        t21 = execute_r33_query(parsed, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": [pkg_b, pkg_a]}, public_contract=pc)
        self.assertEqual(t12["status"], "CONFLICT")
        self.assertEqual(t21["status"], "CONFLICT")
        self.assertEqual(t12["reason"], "AMBIGUOUS_MULTIPLE_ELIGIBLE_PACKAGES")
        self.assertEqual(t12["candidates"], t21["candidates"])

        # No exclusivity when neither source nor contract requires it
        r_no_excl = execute_r33_query(parsed, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": [{"package_id": "p9", "source_role": "Guest", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]}, public_contract=None)
        self.assertEqual(r_no_excl["source_package_id"], "p9")

    def test_06_general_soft_wrap_preprocessor_is_not_trigger_word_hardcoded(self):
        broken = "- Note: This revision replaces\nthe prior draft entry.\n"
        fixed, joins = preprocess_soft_wraps_general(broken)
        self.assertEqual(fixed, "- Note: This revision replaces the prior draft entry.\n")
        self.assertEqual(len(joins), 1)
        # Must NOT collapse headings or bullets!
        struct = "# Heading\n- item one\n- item two\n"
        fixed_s, joins_s = preprocess_soft_wraps_general(struct)
        self.assertEqual(fixed_s, struct)
        self.assertEqual(joins_s, [])

    def test_07_zero_task_hardcoding_in_r33_core_modules(self):
        pkg_dir = LAB / "prototype_m1m2m3_r3_3"
        core_files = [
            "schema.py", "normalize.py", "condition_eval.py", "contract_bridge.py",
            "verifier.py", "skill_codec.py", "extractor_b.py", "extractor_adapters.py", "solver.py",
        ]
        forbidden = [
            "b205", "b206", "b207", "b208", "b209", "b210", "b211", "b212", "b213",
            "b215", "b216", "b217", "b218", "b219", "b220", "case102", "case104",
            "Ivan Petrescu", "Anita", "Slot04", "Slot07", "Beta-17", "Anglophone",
            "Setting Manager", "Tournament Director", "Travel Permit", "blue label",
            "40%", "50%", "0.38", "0.42", "13:29:40Z", "13:29:10Z",
        ]
        for fname in core_files:
            txt = (pkg_dir / fname).read_text(encoding="utf-8")
            for lit in forbidden:
                self.assertNotIn(lit, txt, f"Forbidden literal {lit!r} found in {fname}")

    def test_08_formal_entry_zero_model_integration_pairing_budget_review_attribution(self):
        """Formal-path offline zero-model integration: review.py + results.py + cohort_stats + budget + attribution."""
        import results as b2_results
        import review as b2_review
        from downstream_eval.scoring.evidence_attribution import TrialEvidenceInput, attribute_trial

        # 1. Formal review.py scoped_repair -> invokes 10-layer acceptance!
        orig_skill = b"---\nid: skill-001\nname: demo\ndescription: demo rules\n---\n\nAlways check status.\n"
        rep_bytes, rep_audit = b2_review.scoped_repair(
            orig_skill,
            body_replacements=[("Always check status.", "Always verify official status before finalizing.")],
            acceptance_kwargs={"source_text": "Always verify official status before finalizing."},
        )
        self.assertIn(b"Always verify official status before finalizing.", rep_bytes)
        self.assertIn("acceptance", rep_audit)
        self.assertEqual(rep_audit["acceptance"]["layers"]["1_file_integrity"]["status"], "PASS")
        self.assertEqual(rep_audit["acceptance"]["layers"]["2_source_evidence_binding"]["status"], "PASS")

        # 2. Formal results.py averages() with real parameterized JUnit IDs vs aggregate-only vs mismatched source_bundle_id
        batch = {"tasks": [{"task_id": "t1", "source_bundle_id": "bundle-1"}]}
        swapped_rows = [
            {"task_id": "t1", "kind": "ab", "experiment_id": "exp1", "version": "D0", "label": "P01A",
             "treatment": "OriginalSkill", "status": "SCORED", "cases": 2, "passed": 1,
             "case_results": {"tests.test_mod::test_fn[a]": True, "tests.test_mod::test_fn[b]": False},
             "source_bundle_id": "bundle-1", "task_success": False, "infra_ok": True},
            {"task_id": "t1", "kind": "ab", "experiment_id": "exp1", "version": "D0", "label": "P01B",
             "treatment": "ImprovedSkill", "status": "SCORED", "cases": 2, "passed": 1,
             "case_results": {"tests.test_mod::test_fn[a]": False, "tests.test_mod::test_fn[b]": True},
             "source_bundle_id": "bundle-1", "task_success": False, "infra_ok": True},
        ]
        avg_sw = b2_results.averages(swapped_rows, batch)
        self.assertEqual(avg_sw["paired_summary"]["paired_improved_cases"], 1)
        self.assertEqual(avg_sw["paired_summary"]["paired_regressed_cases"], 1)

        # Aggregate-only rows: summary rates still computed, NO fabricated case_0 transitions!
        agg_only = [{k: v for k, v in r.items() if k != "case_results"} for r in swapped_rows]
        avg_agg = b2_results.averages(agg_only, batch)
        self.assertEqual(avg_agg["by_arm"]["OriginalSkill"]["micro_cases_passed"], 1)
        self.assertEqual(avg_agg["by_arm"]["OriginalSkill"]["micro_cases_total"], 2)
        self.assertEqual(avg_agg["paired_summary"]["matched_pair_count"], 0)

        # Mismatched source_bundle_id -> rejected!
        bad_src = [swapped_rows[0], {**swapped_rows[1], "source_bundle_id": "bundle-OTHER"}]
        avg_bad_src = b2_results.averages(bad_src, batch)
        self.assertEqual(avg_bad_src["paired_summary"]["matched_pair_count"], 0)
        self.assertEqual(avg_bad_src["paired_summary"]["rejected_pair_count"], 1)

        # 3. Formal budget transport branches (big_input, arm_full, retry_last, global_limit)
        async def run_budget_branch(mode: str):
            with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"P1_TRANSPORT_DISCONNECT_RETRIES": "1" if mode == "retry_last" else "0"}):
                glim = 12 if mode == "global_limit" else 24
                f = make_v2_fixture(pathlib.Path(tmp), order=["O1", "O2"], global_limit=glim)
                if mode in ("retry_last", "arm_full", "global_limit"):
                    for _ in range(11 if mode == "retry_last" else 12):
                        n = f.ledger.reserve(f.arm, f.trial, f.lease, 123)
                        f.ledger.headers(n, 200)
                        f.ledger.response(n, SimpleNamespace(prompt_tokens=123, cache_tokens=0, completion_tokens=10))
                if mode == "retry_last":
                    def drop(request):
                        raise httpx.RemoteProtocolError("offline disconnect")
                    f.transport.inner = httpx.MockTransport(drop)
                if mode == "big_input":
                    f.count = 128001
                if mode == "length":
                    f.finish = "length"
                try:
                    await f.send()
                except BudgetStop as err:
                    snap = f.ledger.snapshot()
                    fk = failure_kind({}, error=err, attempts=snap["attempts"])
                    cont = f.ledger.finish(f.arm, f.trial, f.lease, {"infra_ok": fk != "infrastructure_failure", "task_success": False, "skill_read": False})
                    return fk, snap["counts"]["O1"], snap["halt"], cont
            raise AssertionError("Expected BudgetStop")

        self.assertEqual(asyncio.run(run_budget_branch("length"))[:2], ("budget_truncated", 1))
        fk_b, att_b, halt_b, cont_b = asyncio.run(run_budget_branch("big_input"))
        self.assertEqual((fk_b, att_b, cont_b), ("budget_exhausted", 0, True))
        fk_a, att_a, halt_a, cont_a = asyncio.run(run_budget_branch("arm_full"))
        self.assertEqual((fk_a, att_a, cont_a), ("budget_exhausted", 12, True))
        fk_g, att_g, halt_g, cont_g = asyncio.run(run_budget_branch("global_limit"))
        self.assertEqual((fk_g, att_g, cont_g), ("budget_exhausted", 12, False))
        fk_r, att_r, halt_r, cont_r = asyncio.run(run_budget_branch("retry_last"))
        self.assertEqual((fk_r, att_r, cont_r), ("infrastructure_failure", 12, False))

        # 4. Formal evidence_attribution module: passing trial never inherits failure cause!
        attr_pass = attribute_trial(TrialEvidenceInput(
            experiment_id="exp1", task_id="t1", trial_id="P01B", arm="ImprovedSkill",
            status="passed", cases={"tests.test_mod::test_fn[a]": True, "tests.test_mod::test_fn[b]": True},
            skill_bank_count=1, delivered_skill_ids=["skill-001"],
        ))
        self.assertEqual(attr_pass["primary_factor"], "NONE_PASSED")
        self.assertEqual(attr_pass["failed_case_details"], [])
        self.assertFalse(attr_pass["epistemic_flags"]["pass_proves_skill_correct"])


if __name__ == "__main__":
    unittest.main()
