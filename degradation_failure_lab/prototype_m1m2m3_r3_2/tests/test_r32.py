"""R3.2 Unit Tests: Audit Bug Fixes, Verifier Strictness, Anti-Hardcoding & R3.1 Regressions."""
from __future__ import annotations

import pathlib
import sys
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r3_2.extractor_a import extract_a_r31_end_to_end
from prototype_m1m2m3_r3_2.extractor_b import extract_b_general, extract_claims_and_context
from prototype_m1m2m3_r3_2.extractor_c import run_extractor_c_replay
from prototype_m1m2m3_r3_2.normalize import compare_event_identities, parse_event_identity_from_header
from prototype_m1m2m3_r3_2.schema import RelationCandidate
from prototype_m1m2m3_r3_2.skill_codec import parse_r32_skillbank, render_r32_markdown, verify_r32_roundtrip
from prototype_m1m2m3_r3_2.solver import METHODS, evaluate_condition_strict, execute_r32_query
from prototype_m1m2m3_r3_2.verifier import verify_candidates


def _rt(ir):
    md = "# Skill\n" + render_r32_markdown(ir)
    parsed = parse_r32_skillbank({"s": md})
    if not verify_r32_roundtrip(ir, parsed):
        raise AssertionError("R3.2 roundtrip failed")
    return parsed


class TestR32CoreFixes(unittest.TestCase):
    def test_event_identity_binding_positive_and_negative(self):
        # Same event (same division, activity, attempt, subject) -> MATCH
        _, id1 = parse_event_identity_from_header("Event: Division A — Task X — Attempt 2 — Participant: Alpha One — 50.0 kg")
        _, id2 = parse_event_identity_from_header("Event: Division A — Task X — Attempt 2 — Participant: Alpha One — 52.0 kg")
        _, id_other_subj = parse_event_identity_from_header("Event: Division A — Task X — Attempt 2 — Participant: Beta Two — 50.0 kg")
        _, id_other_act = parse_event_identity_from_header("Event: Division A — Task Y — Attempt 2 — Participant: Alpha One — 50.0 kg")
        _, id_bare = parse_event_identity_from_header("Attempt 2")

        self.assertEqual(compare_event_identities(id1, id2), "MATCH")
        self.assertEqual(compare_event_identities(id1, id_other_subj), "MISMATCH")
        self.assertEqual(compare_event_identities(id1, id_other_act), "MISMATCH")
        self.assertEqual(compare_event_identities(id1, id_bare), "INSUFFICIENT")
        self.assertEqual(compare_event_identities(id_bare, id_bare), "INSUFFICIENT")

        # End-to-end decision package test: different participant MUST NOT be linked!
        doc_diff_subj = (
            "## Question 1\n[Artifacts]\n"
            "Artifact 1 — Decision Package (Official)\n"
            "Header: Event: Class M — Routine P — Attempt 2 — Participant: Person A — 100.0 kg\n\n"
            "Artifact 2 — Decision Package (FINAL)\n"
            "Header: Event: Class M — Routine P — Attempt 2 — Participant: Person B — 100.0 kg\n"
            "Note: For this attempt, all earlier versions are superseded by this package.\n"
        )
        ir = _rt(extract_b_general(doc_diff_subj))
        # Must NOT create an edge between artifact-2 and artifact-1!
        cross_edges = [e for e in ir.precedence_edges if "artifact-1" in e.loser_ref]
        self.assertEqual(cross_edges, [])
        q_bare = {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": "Q1", "event_scope": "Attempt 2"}
        for m in METHODS:
            res = execute_r32_query(ir, q_bare, method=m)
            self.assertEqual(res["status"], "UNKNOWN")
            self.assertEqual(res["reason"], "INSUFFICIENT_EVENT_IDENTITY")

        # Same participant & same routine -> passive voice STILL links and resolves!
        doc_same = doc_diff_subj.replace("Person A", "Person B")
        ir_same = _rt(extract_b_general(doc_same))
        self.assertTrue(any("artifact-1" in e.loser_ref for e in ir_same.precedence_edges))
        for m in METHODS:
            res = execute_r32_query(ir_same, q_bare, method=m)
            self.assertEqual(res["status"], "RESOLVED")
            self.assertEqual(res["value"], "artifact-2")

    def test_condition_strict_entailment(self):
        self.assertEqual(evaluate_condition_strict("the container has a crimson tag", {"crimson tag": True}, "sample container"), "SATISFIED")
        self.assertEqual(evaluate_condition_strict("the container has a crimson tag", {"tag": True}, "sample container"), "MISSING")
        self.assertEqual(evaluate_condition_strict("the container has a crimson tag", {"amber tag": True}, "sample container"), "MISSING")
        self.assertEqual(evaluate_condition_strict("the container has a crimson tag", {"crimson tag": False}, "sample container"), "UNSATISFIED")
        self.assertEqual(evaluate_condition_strict("the container has a crimson tag", {"not crimson tag": True}, "sample container"), "UNSATISFIED")
        self.assertEqual(evaluate_condition_strict("the container has a crimson tag", {"the container has a crimson tag": True}, "sample container"), "SATISFIED")

    def test_draft_status_object_and_scope_isolation(self):
        doc_iso = (
            "# User Questions\n## Question 1\n[Artifacts]\n"
            "Artifact 1 — Entry Policy\n"
            "Only the Gate Officer issues the Entry Pass.\n"
            "Draft passes are eligible.\n"
            "Draft receipts must be rejected.\n"
        )
        ir = _rt(extract_b_general(doc_iso))
        q_pass = {
            "query_type": "package_selection", "target_object": "Entry Pass", "scope_id": "Q1",
            "decision_packages": [{"package_id": "p1", "source_role": "Gate Officer", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}}],
        }
        for m in METHODS:
            res = execute_r32_query(ir, q_pass, method=m)
            self.assertEqual(res["status"], "RESOLVED")
            self.assertEqual(res["source_package_id"], "p1")

        # Same object conflict inside Q1 STILL detects conflict!
        doc_conf = doc_iso + "Draft passes must be rejected.\n"
        ir_c = _rt(extract_b_general(doc_conf))
        for m in METHODS:
            res = execute_r32_query(ir_c, q_pass, method=m)
            self.assertEqual(res["status"], "CONFLICT")
            self.assertEqual(res["reason"], "STATUS_POLICY_CONFLICT:draft")

    def test_two_pass_log_note_before_entries_and_passive(self):
        doc = (
            "## Question 3\n[Artifacts]\n"
            "Artifact 1 — System Event Log\n"
            "Notes: Earlier entries are superseded by HALT.\n"
            "- 2025-08-01 09:15: HALT due to sensor fault.\n"
            "- 2025-08-01 09:00: OPEN.\n"
            "- 2025-08-01 08:45: STANDBY.\n"
        )
        ir = _rt(extract_b_general(doc))
        self.assertEqual(len(ir.precedence_edges), 2)
        q = {"query_type": "claim_resolution", "claim_kind": "EVENT_ENTRY", "target_object": "event_status", "unit": "status", "scope_id": "Q3"}
        for m in METHODS:
            res = execute_r32_query(ir, q, method=m)
            self.assertEqual(res["status"], "RESOLVED")
            self.assertEqual(res["value"], "HALT")

    def test_table_override_entity_key_only_no_number_collision(self):
        doc = (
            "## Question 4\n[Artifacts]\n"
            "Artifact 1: Rack Layout Map & Limits\n"
            "- Level A width map (m):\n"
            "  - Bay01: 0.35\n"
            "  - Bay02: 0.44\n"
            "- Note: An earlier draft map lists Bay01 as 0.44 m; that draft was superseded yesterday by this table.\n"
        )
        ir = _rt(extract_b_general(doc))
        self.assertEqual(len(ir.precedence_edges), 1)
        self.assertEqual(ir.precedence_edges[0].target_object, "bay01")
        q1 = {"query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "Bay01", "unit": "meter", "scope_id": "Q4"}
        q2 = {"query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "Bay02", "unit": "meter", "scope_id": "Q4"}
        for m in METHODS:
            self.assertEqual(execute_r32_query(ir, q1, method=m)["value"], "0.35")
            self.assertEqual(execute_r32_query(ir, q2, method=m)["value"], "0.44")

    def test_negative_controls_no_spurious_edges(self):
        neg_doc = (
            "# Rules\n"
            "Every submission passes review. No exceptions.\n"
            "At an unsignalized intersection, higher-priority queues move first. "
            "If two items conflict with the same priority, the lower ID moves first.\n"
            "If and only if approved: include an approval token; otherwise include rejection_reasons.\n"
        )
        ir = _rt(extract_b_general(neg_doc))
        self.assertEqual(len(ir.precedence_edges), 0)

    def test_verifier_rejects_bad_candidates(self):
        src = (
            "# Policy\n"
            "Manual v1: Maximum allowed age threshold for sample tube: 10 days.\n"
            "Manual v2: Maximum allowed age threshold for sample tube: 20 days.\n"
            "Only if the tube has a green cap, Version v2 overrides Version v1.\n"
            "It is false that Version v1 overrides Version v2.\n"
            "All records undergo audit. No exceptions.\n"
        )
        claims, _, _ = extract_claims_and_context(src)

        bad_cands = [
            # 1. Hallucinated quote
            RelationCandidate("C1", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", None, None, None, "Fabricated quote not in document.", 1, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # 2. Non-relation 'No exceptions'
            RelationCandidate("C2", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", None, None, None, "All records undergo audit. No exceptions.", 6, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # 3. Negation mismatch
            RelationCandidate("C3", "POLICY_OVERRIDE", "GLOBAL", "any", "v1", "v2", "AFFIRMATIVE", None, None, None, "It is false that Version v1 overrides Version v2.", 5, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # 4. Reversed direction
            RelationCandidate("C4", "POLICY_OVERRIDE", "GLOBAL", "any", "v1", "v2", "AFFIRMATIVE", "the tube has a green cap", None, None, "Only if the tube has a green cap, Version v2 overrides Version v1.", 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # 5. Dropped condition
            RelationCandidate("C5", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", None, None, None, "Only if the tube has a green cap, Version v2 overrides Version v1.", 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # 6. Ungrounded condition
            RelationCandidate("C6", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", "purple seal", None, None, "Only if the tube has a green cap, Version v2 overrides Version v1.", 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
            # 7. Fatal uncertainty abstention
            RelationCandidate("C7", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", "the tube has a green cap", None, None, "Only if the tube has a green cap, Version v2 overrides Version v1.", 4, "EXTRACTOR_C_GEMINI_ASSISTED", uncertainty="AMBIGUOUS_REFERENCE"),
            # 8. Valid candidate (MUST pass!)
            RelationCandidate("C8", "POLICY_OVERRIDE", "GLOBAL", "any", "v2", "v1", "AFFIRMATIVE", "the tube has a green cap", None, None, "Only if the tube has a green cap, Version v2 overrides Version v1.", 4, "EXTRACTOR_C_GEMINI_ASSISTED"),
        ]
        edges, log = verify_candidates(src, claims, bad_cands)
        by_id = {r.candidate_id: r for r in log}
        self.assertEqual(by_id["C1"].reason, "UNGROUNDED_EVIDENCE")
        self.assertEqual(by_id["C2"].reason, "NO_RELATION_CUE")
        self.assertEqual(by_id["C3"].reason, "NEGATION_MISMATCH")
        self.assertEqual(by_id["C4"].reason, "DIRECTION_REVERSED")
        self.assertEqual(by_id["C5"].reason, "MISSING_CONDITION_FROM_EVIDENCE")
        self.assertEqual(by_id["C6"].reason, "UNGROUNDED_CONDITION")
        self.assertTrue(by_id["C7"].reason.startswith("FATAL_UNCERTAINTY"))
        self.assertTrue(by_id["C8"].accepted)
        self.assertEqual(len(edges), 1)

    def test_zero_task_hardcoding_in_core_modules(self):
        pkg_dir = LAB_ROOT / "prototype_m1m2m3_r3_2"
        core_files = [
            "schema.py", "normalize.py", "skill_codec.py", "verifier.py",
            "solver.py", "extractor_a.py", "extractor_b.py", "extractor_c.py", "anonymizer.py",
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


if __name__ == "__main__":
    unittest.main()
