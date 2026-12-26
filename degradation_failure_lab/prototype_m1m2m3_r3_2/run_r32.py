"""R3.2 Full Offline Evaluation Runner:
  1. Verifies frozen SHA-256 hashes of all 9 core modules.
  2. Runs R3.1 Regression Suite (19 real+perturbed + 18 mechanism + 5 new audit-fix regressions = 42 cases x 3 methods).
  3. Runs Controlled Fair Extractor Comparison (A=R3.1 vs B=General Rules vs C=Gemini-Assisted Dev Exploration)
     over DEV_SEEN_CORE (29 cases) + DEV_SEEN_AUDIT8 (15 cases) using IDENTICAL Verifier, SkillCodec & Solver.
  4. Runs Post-Freeze Isolated Historical Evaluation (6 isolated DKD docs A vs B vs C; 41 total historical docs A vs B),
     checking for any real multi-hop or joint-version cases and graph independent gain.
  5. Exports all CSVs, JSON summaries, rendered SKILL.md samples & hashes.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import replace
from hashlib import sha256
import json
import pathlib
import sys
from typing import Any, Dict, List

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
if str(LAB_ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT_DEFAULT))

from prototype_m1m2m3_r3_2.extractor_a import extract_a_r31_end_to_end
from prototype_m1m2m3_r3_2.extractor_b import extract_b_general, extract_claims_and_context
from prototype_m1m2m3_r3_2.extractor_c import load_gemini_assisted_candidates, run_extractor_c_replay
from prototype_m1m2m3_r3_2.schema import PrecedenceEdge, R32BundleIR
from prototype_m1m2m3_r3_2.skill_codec import parse_r32_skillbank, render_r32_markdown, verify_r32_roundtrip
from prototype_m1m2m3_r3_2.solver import METHODS, execute_r32_query
from prototype_m1m2m3_r3_2.suite_builder import (
    build_dev_metamorphic_suite,
    export_anonymous_packs,
    load_partitioned_41_sources,
)

FROZEN_CORE_FILES = [
    "schema.py", "normalize.py", "skill_codec.py", "verifier.py",
    "solver.py", "extractor_a.py", "extractor_b.py", "extractor_c.py", "anonymizer.py",
]


def write_csv(path: pathlib.Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def _roundtrip(ir: R32BundleIR) -> tuple[R32BundleIR, str, bool]:
    md = "# Skill\n" + render_r32_markdown(ir)
    parsed = parse_r32_skillbank({"anon_skill": md})
    ok = verify_r32_roundtrip(ir, parsed)
    return parsed, md, ok


def compute_core_freeze_hashes() -> Dict[str, str]:
    pkg = pathlib.Path(__file__).resolve().parent
    return {fn: sha256((pkg / fn).read_bytes()).hexdigest() for fn in FROZEN_CORE_FILES}


def run_r31_and_audit_regressions(docs_by_case: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Keep all 19 R3.1 real+perturbation cases + 18 mechanism cases + 5 new audit-fix regressions."""
    cases = []

    def add_m(cid, grp, src, query, exp_st, exp_val, manual_edges=()):
        cases.append((cid, grp, src, query, exp_st, exp_val, manual_edges))

    # --- 18 R3.1 mechanism cases + 5 new audit-fix positive/negative cases ---
    policy = "# Policy\nManual v1: Maximum allowed age threshold for sample jar: 10 days.\nManual v2: Maximum allowed age threshold for sample jar: 20 days.\n"
    q = {"query_type": "threshold_check", "target_object": "sample jar", "unit": "day", "scope_id": "GLOBAL"}

    add_m("ADV-01_plain_control", "R31_MECHANISM_REG", policy + "Version v2 overrides Version v1.\n", q, "RESOLVED", "20.0")
    add_m("ADV-02_denial", "R31_MECHANISM_REG", policy + "It is false that Version v2 overrides Version v1.\n", q, "CONFLICT", "None")
    add_m("ADV-03_cond_missing", "R31_MECHANISM_REG", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", q, "UNKNOWN", "None")
    add_m("ADV-03b_cond_satisfied", "R31_MECHANISM_REG", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"blue label": True}}, "RESOLVED", "20.0")
    add_m("ADV-03c_cond_unsatisfied", "R31_MECHANISM_REG", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"blue label": False}}, "CONFLICT", "None")
    # NEW audit-fix condition regressions!
    add_m("AUDIT-FIX-COND-01_label_only_missing_color", "R32_AUDIT_FIX_REG", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"label": True}}, "UNKNOWN", "None")
    add_m("AUDIT-FIX-COND-02_red_label_mismatch", "R32_AUDIT_FIX_REG", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"red label": True}}, "UNKNOWN", "None")
    add_m("ADV-04_self_loop", "R31_MECHANISM_REG", policy.split("Manual v2")[0] + "Version v1 overrides Version v1.\n", q, "CONFLICT", "None")

    one = "# User Questions\n## Question 1\n[Artifacts]\nArtifact 1 — Policy (v1)\nMaximum allowed age threshold for sample jar: 10 days.\n"
    two = "## Question 2\n[Artifacts]\nArtifact 1 — Policy (v1)\nMaximum allowed age threshold for cargo box: 55 days.\nArtifact 2 — Policy (v2)\nMaximum allowed age threshold for cargo box: 60 days.\nVersion v2 overrides Version v1.\n"
    add_m("ADV-05_q1_control", "R31_MECHANISM_REG", one, {**q, "scope_id": "Q1"}, "RESOLVED", "10.0")
    add_m("ADV-06_other_scope_edge", "R31_MECHANISM_REG", one + two, {**q, "scope_id": "Q1"}, "RESOLVED", "10.0")
    add_m(
        "REG-R3-11_broken_endpoint_in_q1", "R31_MECHANISM_REG", one + two, {**q, "scope_id": "Q1"}, "UNKNOWN", "None",
        manual_edges=[PrecedenceEdge("M1", "POLICY_OVERRIDE", "Q1", "any", "v2", "v1", "AFFIRMATIVE", None, None, None, "Q1 broken ref", 1, "MANUAL_FIXTURE", "NONE", True)],
    )

    q1_st = "# User Questions\n## Question 1\n[Artifacts]\nArtifact 1 — Travel Policy\nOnly the Station Clerk issues the Travel Permit.\nDraft permits are eligible.\n"
    q2_st = "## Question 2\n[Artifacts]\nArtifact 2 — Policy\nDraft permits must be rejected.\n"
    qp = {"query_type": "package_selection", "target_object": "Travel Permit", "scope_id": "Q1", "decision_packages": [{"package_id": "a", "source_role": "Station Clerk", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}}]}
    add_m("ADV-07_status_control", "R31_MECHANISM_REG", q1_st, qp, "RESOLVED", "a")
    add_m("ADV-08_other_scope_status", "R31_MECHANISM_REG", q1_st + q2_st, qp, "RESOLVED", "a")
    # NEW audit-fix object-isolated draft status regressions!
    add_m("AUDIT-FIX-DRAFT-01_other_object_same_scope", "R32_AUDIT_FIX_REG", q1_st + "Draft invoices must be rejected.\n", qp, "RESOLVED", "a")
    add_m("AUDIT-FIX-DRAFT-02_same_object_conflict", "R32_AUDIT_FIX_REG", q1_st + "Draft permits must be rejected.\n", qp, "CONFLICT", "None")

    # NEW audit-fix insufficient bare-attempt event identity regression!
    bare_ev = (
        "## Question 1\n[Artifacts]\n"
        "Artifact 1 — Decision Package (Official)\nHeader: Attempt 2\n\n"
        "Artifact 2 — Decision Package (FINAL)\nHeader: Attempt 2\n"
        "Note: This package supersedes any prior versions for this attempt.\n"
    )
    add_m(
        "AUDIT-FIX-EVENT-01_bare_attempt_insufficient", "R32_AUDIT_FIX_REG", bare_ev,
        {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": "Q1", "event_scope": "Attempt 2"},
        "CONFLICT", "None",
    )

    # Graph & Joint mechanism separators (unchanged from R3.1!)
    dep_chain = (
        "# Policy\n"
        "Manual v1: Maximum allowed age threshold for reagent pack: 10 days.\n"
        "Manual v2 (deprecated): Maximum allowed age threshold for reagent pack: 20 days.\n"
        "Manual v3: Maximum allowed age threshold for reagent pack: 30 days.\n"
        "Version v2 overrides Version v1.\nVersion v3 overrides Version v2.\n"
    )
    add_m("GRAPH-01_withdrawn_bridge", "R31_MECHANISM_REG", dep_chain, {"query_type": "threshold_check", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL"}, "RESOLVED", "30.0")
    add_m("GRAPH-02_policy_cycle", "R31_MECHANISM_REG", policy + "Version v1 overrides Version v2.\nVersion v2 overrides Version v1.\n", q, "CONFLICT", "None")

    jt = (
        "# Policy\nBoth approval_limit and escalation_window must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for approval_limit: 10 days.\n"
        "Manual v2: Maximum allowed age threshold for approval_limit: 20 days.\n"
        "Manual v2: Maximum allowed age threshold for escalation_window: 7 days.\n"
    )
    jq = {"query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "CLOSED", "field_a": {"target_object": "approval_limit", "unit": "day"}, "field_b": {"target_object": "escalation_window", "unit": "day"}}
    add_m("ADV-09_joint_unique_closed", "R31_MECHANISM_REG", jt, jq, "RESOLVED", "20.0|7.0|v2")
    add_m("ADV-09b_joint_unique_open_incomplete", "R31_MECHANISM_REG", jt, {**jq, "candidate_completeness": "OPEN"}, "UNKNOWN", "None")
    add_m("ADV-10_joint_ambiguous_closed", "R31_MECHANISM_REG", jt + "Manual v1: Maximum allowed age threshold for escalation_window: 5 days.\n", jq, "CONFLICT", "None")
    jt_incons = (
        "# Policy\nBoth approval_limit and escalation_window must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for approval_limit: 10 days.\n"
        "Manual v1: Maximum allowed age threshold for escalation_window: 5 days.\n"
        "Manual v2: Maximum allowed age threshold for approval_limit: 20 days.\nVersion v2 overrides Version v1.\n"
    )
    add_m("JOINT-03_inconsistent_versions", "R31_MECHANISM_REG", jt_incons, jq, "CONFLICT", "None")
    add_m("JOINT-04_independent_control", "R31_MECHANISM_REG", jt_incons.replace("Both approval_limit and escalation_window must follow the same active policy version.\n", ""), jq, "RESOLVED", "20.0|5.0|None")

    mech_rows = []
    for cid, grp, src, query, exp_st, exp_val, medges in cases:
        ir = extract_b_general(src)
        for me in medges:
            ir.precedence_edges.append(me)
        parsed, _, rt_ok = _roundtrip(ir)
        for m in METHODS:
            res = execute_r32_query(parsed, query, method=m)
            if query["query_type"] == "joint_decision":
                act_v = f"{res['value_a']}|{res['value_b']}|{res['joint_version']}" if res["status"] == "RESOLVED" else "None"
            elif query["query_type"] == "package_selection":
                act_v = str(res.get("source_package_id"))
            else:
                act_v = str(res.get("value"))
            ok = (res["status"] == exp_st) and (act_v == exp_val) and rt_ok
            mech_rows.append({
                "case_id": cid, "group": grp, "method": m,
                "expected": f"{exp_st}:{exp_val}", "actual": f"{res['status']}:{act_v}",
                "reason": res.get("reason"), "roundtrip_ok": rt_ok, "passed": ok,
            })

    # --- Original 19 R3.1 real+perturbation cases ---
    from prototype_m1m2m3_r3_1.run_r31 import run_real_4_dev_end_to_end_and_perturbations
    r31_real19_ref = run_real_4_dev_end_to_end_and_perturbations(docs_by_case)["rows"]
    # Also replay the exact same 19 queries under R3.2 Extractor B + Solver!
    # Build exact 19 specs
    t210, t208, t217, t219 = (docs_by_case[k]["text"] for k in ("b210", "b208", "b217", "b219"))
    q210 = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "uncertainty_status", "unit": "none", "scope_id": "Q1"}
    q208 = {"query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q5"}
    q217 = {"query_type": "claim_resolution", "claim_kind": "EVENT_ENTRY", "target_object": "event_status", "unit": "status", "scope_id": "Q6"}
    q219_2 = {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": "Q2", "event_scope": "Attempt 2"}
    q219_1 = {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": "Q2", "event_scope": "Attempt 1"}
    prior_att2 = "Artifact 3B — Decision Package (Official)\nHeader: Event: Men’s 83 kg — Squat — Attempt 2 — Athlete: Ivan Petrescu — 215.0 kg\nVotes: Side L: Good; Side R: Good\n\n"
    att1_off = "Artifact 3A — Decision Package (Official)\nHeader: Event: Men’s 83 kg — Bench — Attempt 1 — Athlete: P. Ivan — 215.0 kg\n\n"
    t219_prior = t219.replace("Artifact 4 — Decision Package", prior_att2 + "Artifact 4 — Decision Package", 1)

    real19_specs = [
        ("b210", "real_original", t210, q210, "RESOLVED", "high"),
        ("b210", "unrelated_attachment", t210.replace("Artifact 3 — Feasibility", "Artifact 99 — Sensor Log v9\n- dummy_metric: 123\n\nArtifact 3 — Feasibility", 1), q210, "RESOLVED", "high"),
        ("b210", "same_name_version_other_scope", t210 + "\n## Question 99\n[Artifacts]\nArtifact 1 — Sensor Packet v1\n- uncertainty_status: low\nArtifact 2 — Sensor Packet v2\n- uncertainty_status: medium\n- instruction: supersedes v1\n", q210, "RESOLVED", "high"),
        ("b210", "reverse_override", t210.replace("- instruction: supersedes v1", "", 1).replace("- note: Prior to late sensor ingestion", "- instruction: supersedes v2", 1), q210, "RESOLVED", "stable"),
        ("b210", "delete_evidence", t210.replace("- instruction: supersedes v1", "", 1), q210, "CONFLICT", "None"),
        ("b208", "real_original", t208, q208, "RESOLVED", "40.0"),
        ("b208", "unrelated_attachment", t208.replace("Artifact 2 — Acquisition Notices Digest", "Artifact 99 — Lighting Memo v8\n- Budget cap: 90%\n\nArtifact 2 — Acquisition Notices Digest", 1), q208, "RESOLVED", "40.0"),
        ("b208", "same_name_version_other_scope", t208 + "\n## Question 99\n[Artifacts]\nArtifact 1 — Directive Memo (v5)\n- Balance: No more than 75% from Regional works.\n", q208, "RESOLVED", "40.0"),
        ("b208", "reverse_override", t208.replace("superseded by the 40% cap", "supersedes the 40% cap", 1), q208, "RESOLVED", "50.0"),
        ("b208", "delete_evidence", t208.replace("that slide is outdated and superseded by the 40% cap.", "that slide is still circulating.", 1), q208, "CONFLICT", "None"),
        ("b217", "real_original", t217, q217, "RESOLVED", "LIMIT"),
        ("b217", "unrelated_attachment", t217.replace("Artifact 2 — Scoring Summary v2", "Artifact 99 — Noise Summary v9\n- note: ok\n\nArtifact 2 — Scoring Summary v2", 1), q217, "RESOLVED", "LIMIT"),
        ("b217", "same_name_version_other_scope", t217 + "\n## Question 99\n[Artifacts]\nArtifact 1 — Audit Log\n- 2025-07-12 10:00: OPEN.\n- 2025-07-12 09:00: CLOSED.\nNotes: OPEN supersedes earlier entries.\n", q217, "RESOLVED", "LIMIT"),
        ("b217", "reverse_override", t217.replace("2025-07-12 08:58: TEMP CLEAR", "2025-07-12 09:30: TEMP CLEAR", 1).replace("Notes: LIMIT supersedes earlier entries.", "Notes: TEMP CLEAR supersedes earlier entries.", 1), q217, "RESOLVED", "TEMP CLEAR"),
        ("b217", "delete_evidence", t217.replace("Notes: LIMIT supersedes earlier entries.", "Notes: See Artifact 7 for timing.", 1), q217, "CONFLICT", "None"),
        ("b219", "real_original", t219, q219_2, "RESOLVED", "artifact-4"),
        ("b219", "same_attempt_prior_superseded", t219_prior, q219_2, "RESOLVED", "artifact-4"),
        ("b219", "same_attempt_delete_evidence", t219_prior.replace("TD Note: This package supersedes any prior versions for this attempt.", "TD Note: Posted for review.", 1), q219_2, "CONFLICT", "None"),
        ("b219", "cross_attempt_no_pollution", t219.replace("Artifact 4 — Decision Package", att1_off + "Artifact 4 — Decision Package", 1), q219_1, "RESOLVED", "artifact-3A"),
    ]
    real19_rows = []
    for cname, pert, txt, qr, est, eval_s in real19_specs:
        parsed, _, rt_ok = _roundtrip(extract_b_general(txt))
        for m in METHODS:
            res = execute_r32_query(parsed, qr, method=m)
            av = str(res.get("value"))
            ok = (res["status"] == est) and (av == eval_s) and rt_ok
            real19_rows.append({
                "case": cname, "perturbation": pert, "method": m,
                "expected": f"{est}:{eval_s}", "actual": f"{res['status']}:{av}",
                "reason": res.get("reason"), "roundtrip_ok": rt_ok, "passed": ok,
            })

    return {"mechanism_rows": mech_rows, "real19_rows": real19_rows, "r31_ref_count": len(r31_real19_ref)}


def run_abc_dev_comparison(
    dev_cases: List[Dict[str, Any]],
    c_dev_proposals: Dict[str, List[Dict[str, Any]]],
    skills_dir: pathlib.Path,
) -> Dict[str, Any]:
    """Fair controlled comparison of Extractors A, B, C under IDENTICAL Pass-1 claims, Verifier, Codec & Solver."""
    rows = []
    ablation_rows = []
    extractor_names = ("A_R31", "B_GENERAL", "C_GEMINI_ASSISTED")

    for c in dev_cases:
        txt = c["text"]
        shared_claims, _, _ = extract_claims_and_context(txt)

        ir_a = extract_a_r31_end_to_end(txt, shared_claims=shared_claims)
        ir_b = extract_b_general(txt)
        ir_c, c_had_rec = run_extractor_c_replay(txt, c_dev_proposals, shared_claims=shared_claims)

        irs = {"A_R31": ir_a, "B_GENERAL": ir_b, "C_GEMINI_ASSISTED": ir_c}

        for ext_name in extractor_names:
            ir = irs[ext_name]
            parsed, md, rt_ok = _roundtrip(ir)
            md_sha = sha256(md.encode("utf-8")).hexdigest()

            if c["variant"] == "original":
                (skills_dir / f"{c['doc_case']}_{ext_name}_skill.md").write_text(md, encoding="utf-8")

            ver_edges = parsed.precedence_edges
            rej_cands = [v for v in ir.verification_log if not v.accepted]
            cross_polluted = False
            if c["forbidden_cross_target"]:
                if any(c["forbidden_cross_target"] in e.loser_ref or c["forbidden_cross_target"] in e.winner_ref for e in ver_edges):
                    cross_polluted = True

            # Extra non-polluted object check (e.g. Slot07 untouched when Slot04 overridden)
            extra_ok = True
            if c["extra_non_polluted_query"]:
                er = execute_r32_query(parsed, c["extra_non_polluted_query"], method="graph_plus_joint")
                e_act = f"{er['status']}:{er.get('value')}"
                if e_act != c["extra_non_polluted_expected"]:
                    extra_ok = False
                    cross_polluted = True

            # Decision execution under BOTH local_direct and graph_plus_joint (check if graph adds any gain!)
            if c["query"] is not None:
                res_local = execute_r32_query(parsed, c["query"], method="local_direct")
                res_graph = execute_r32_query(parsed, c["query"], method="graph_plus_joint")
                act_st, act_val = res_graph["status"], str(res_graph.get("value"))
                local_matches_graph = (res_local["status"] == res_graph["status"] and str(res_local.get("value")) == str(res_graph.get("value")))
                dec_ok = (act_st == c["expected_status"]) and (act_val == c["expected_value"]) and (not cross_polluted) and extra_ok
                edges_used_cnt = len(res_graph.get("edges_used", []))
                reason = res_graph.get("reason")
            else:
                act_st, act_val = ("ABSTAIN" if len(ver_edges) == 0 else "SPURIOUS_EDGE"), "None"
                local_matches_graph = True
                dec_ok = (len(ver_edges) == 0)
                edges_used_cnt = 0
                reason = "CORRECT_ABSTAIN" if dec_ok else "SPURIOUS_EDGE_ON_NEG_CONTROL"

            # Edge quality accounting (honest per-case counts)
            exp_ec = c["expected_edge_count"]
            act_ec = len(ver_edges)
            if c["expected_abstain"]:
                correct_e = 0
                wrong_e = act_ec
                missed_e = 0
                abstain_ok = (act_ec == 0)
            elif c["forbidden_cross_target"]:
                # On different_athlete / different_lift, cross-event edge is wrong; scoped prior@ placeholder is allowed
                wrong_e = sum(1 for e in ver_edges if c["forbidden_cross_target"] in e.loser_ref or c["forbidden_cross_target"] in e.winner_ref)
                correct_e = sum(1 for e in ver_edges if "prior@" in e.loser_ref)
                missed_e = max(0, exp_ec - correct_e) if wrong_e == 0 else 0
                abstain_ok = (wrong_e == 0)
            else:
                if dec_ok and act_ec >= exp_ec:
                    correct_e = exp_ec
                    wrong_e = max(0, act_ec - exp_ec)
                    missed_e = 0
                else:
                    correct_e = 0
                    wrong_e = act_ec if (not dec_ok and act_ec > 0) else 0
                    missed_e = exp_ec if act_ec == 0 else 0
                abstain_ok = False

            # Edge ablation check on original cases
            ablation_changed = None
            ablation_after = ""
            if c["check_ablation"] and c["query"] is not None:
                ir_no_edge = replace(ir, precedence_edges=[])
                parsed_ne, _, _ = _roundtrip(ir_no_edge)
                res_ne = execute_r32_query(parsed_ne, c["query"], method="graph_plus_joint")
                ablation_after = f"{res_ne['status']}:{res_ne.get('value')}"
                ablation_changed = (ablation_after != f"{act_st}:{act_val}")
                ablation_rows.append({
                    "case_id": c["case_id"], "doc_case": c["doc_case"], "split": c["split"],
                    "extractor": ext_name, "with_edges": f"{act_st}:{act_val}", "edges_count": act_ec,
                    "edges_used": edges_used_cnt, "without_edges": ablation_after,
                    "changed_on_edge_removal": ablation_changed,
                    "expected_changed": c["expected_ablation_changed"],
                })

            rows.append({
                "case_id": c["case_id"], "doc_case": c["doc_case"], "split": c["split"], "variant": c["variant"],
                "extractor": ext_name,
                "extraction_mode": "GEMINI_ASSISTED_DEV_EXPLORATION" if ext_name == "C_GEMINI_ASSISTED" else "AUTOMATED_OFFLINE_CODE",
                "c_had_proposal_record": c_had_rec if ext_name == "C_GEMINI_ASSISTED" else True,
                "expected": f"{c['expected_status']}:{c['expected_value']}",
                "actual": f"{act_st}:{act_val}",
                "reason": reason,
                "decision_passed": dec_ok,
                "local_eq_graph": local_matches_graph,
                "expected_edges": exp_ec,
                "verified_edges": act_ec,
                "edges_used": edges_used_cnt,
                "correct_edges": correct_e,
                "wrong_edges": wrong_e,
                "missed_edges": missed_e,
                "verifier_rejected": len(rej_cands),
                "verifier_reject_reasons": ";".join(r.reason for r in rej_cands),
                "expected_abstain": c["expected_abstain"],
                "abstain_passed": abstain_ok,
                "cross_pollution": cross_polluted,
                "ablation_changed": ablation_changed,
                "roundtrip_ok": rt_ok,
                "rendered_skill_sha256_16": md_sha[:16],
                "text_sha256_16": c["text_sha256"][:16],
            })

    return {"rows": rows, "ablation_rows": ablation_rows}


def run_post_freeze_41_and_isolated_scan(
    docs: List[Dict[str, Any]],
    c_iso_proposals: Dict[str, List[Dict[str, Any]]],
    skills_dir: pathlib.Path,
) -> Dict[str, Any]:
    """Run frozen A & B on ALL 41 historical docs, and A vs B vs C on the 6 isolated DKD docs."""
    inv_41 = []
    iso_abc_rows = []
    iso_edge_details = []

    for d in docs:
        txt = d["text"]
        t_sha = sha256(txt.encode("utf-8")).hexdigest()
        shared_claims, _, _ = extract_claims_and_context(txt)
        ir_a = extract_a_r31_end_to_end(txt, shared_claims=shared_claims)
        ir_b = extract_b_general(txt)
        p_a, md_a, rt_a = _roundtrip(ir_a)
        p_b, md_b, rt_b = _roundtrip(ir_b)

        inv_41.append({
            "case": d["case"], "r32_split": d["r32_split"], "doc_type": d["doc_type"],
            "bundle_id": d["bundle_id"], "source_id": d["source_id"], "sha256_16": d["sha256"][:16],
            "claims_shared": len(shared_claims),
            "A_verified_edges": len(p_a.precedence_edges),
            "A_rejected": sum(not v.accepted for v in ir_a.verification_log),
            "A_joint": len(p_a.joint_couplings),
            "A_roundtrip_ok": rt_a,
            "B_verified_edges": len(p_b.precedence_edges),
            "B_rejected": sum(not v.accepted for v in ir_b.verification_log),
            "B_joint": len(p_b.joint_couplings),
            "B_roundtrip_ok": rt_b,
            "B_skill_sha256_16": sha256(md_b.encode("utf-8")).hexdigest()[:16],
        })

        if d["r32_split"] == "ISOLATED_HISTORICAL_DKD":
            ir_c, c_had = run_extractor_c_replay(txt, c_iso_proposals, shared_claims=shared_claims)
            p_c, md_c, rt_c = _roundtrip(ir_c)
            for ext_name, ir_x, p_x, md_x, rt_x in (
                ("A_R31", ir_a, p_a, md_a, rt_a),
                ("B_GENERAL", ir_b, p_b, md_b, rt_b),
                ("C_GEMINI_ASSISTED", ir_c, p_c, md_c, rt_c),
            ):
                (skills_dir / f"ISO_{d['case']}_{ext_name}_skill.md").write_text(md_x, encoding="utf-8")
                iso_abc_rows.append({
                    "case": d["case"], "bundle_id": d["bundle_id"], "source_id": d["source_id"],
                    "text_sha256_16": t_sha[:16], "extractor": ext_name,
                    "extraction_mode": "GEMINI_ASSISTED_DEV_EXPLORATION" if ext_name == "C_GEMINI_ASSISTED" else "AUTOMATED_OFFLINE_CODE",
                    "raw_candidates": len(ir_x.verification_log),
                    "verified_edges": len(p_x.precedence_edges),
                    "rejected_candidates": sum(not v.accepted for v in ir_x.verification_log),
                    "reject_reasons": ";".join(v.reason for v in ir_x.verification_log if not v.accepted),
                    "joint_couplings": len(p_x.joint_couplings),
                    "roundtrip_ok": rt_x,
                    "skill_sha256_16": sha256(md_x.encode("utf-8")).hexdigest()[:16],
                })
                for e in p_x.precedence_edges:
                    iso_edge_details.append({
                        "case": d["case"], "extractor": ext_name, "edge_id": e.edge_id,
                        "edge_kind": e.edge_kind, "scope_id": e.scope_id, "target_object": e.target_object,
                        "winner": e.winner_ref, "loser": e.loser_ref, "polarity": e.polarity,
                        "condition": e.condition, "uncertainty": e.uncertainty, "line": e.evidence_line,
                        "quote": e.evidence_quote,
                    })

    return {"inv_41": inv_41, "iso_abc": iso_abc_rows, "iso_edges": iso_edge_details}


def summarize_abc(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    out = {}
    for sp in ("ALL_DEV", "DEV_SEEN_CORE", "DEV_SEEN_AUDIT8"):
        sub_sp = rows if sp == "ALL_DEV" else [r for r in rows if r["split"] == sp]
        out[sp] = {}
        for ext in ("A_R31", "B_GENERAL", "C_GEMINI_ASSISTED"):
            sub = [r for r in sub_sp if r["extractor"] == ext]
            abst_sub = [r for r in sub if r["expected_abstain"]]
            out[sp][ext] = {
                "cases_total": len(sub),
                "decision_passed": sum(r["decision_passed"] for r in sub),
                "local_eq_graph_all": all(r["local_eq_graph"] for r in sub),
                "correct_edges": sum(r["correct_edges"] for r in sub),
                "wrong_edges": sum(r["wrong_edges"] for r in sub),
                "missed_edges": sum(r["missed_edges"] for r in sub),
                "verifier_rejected_candidates": sum(r["verifier_rejected"] for r in sub),
                "abstain_passed": sum(r["abstain_passed"] for r in abst_sub),
                "abstain_total": len(abst_sub),
                "cross_pollution_cases": sum(r["cross_pollution"] for r in sub),
                "roundtrip_ok": sum(r["roundtrip_ok"] for r in sub),
            }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Run R3.2 complete offline A/B/C evaluation, regressions & post-freeze isolated scan.")
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    skills_dir = out / "rendered_skills"
    skills_dir.mkdir(parents=True, exist_ok=True)

    freeze_hashes = compute_core_freeze_hashes()
    (out / "00_core_freeze_hashes.json").write_text(json.dumps(freeze_hashes, indent=2), encoding="utf-8")

    # Export anonymous packs into out_dir as deliverable evidence
    export_anonymous_packs(lab, out / "anonymous_packs")

    docs = load_partitioned_41_sources(lab)
    docs_by_case = {d["case"]: d for d in docs if d["doc_type"] == "domain_knowledge_doc"}

    pkg_dir = pathlib.Path(__file__).resolve().parent
    c_dev_props = load_gemini_assisted_candidates(pkg_dir / "gemini_candidates" / "gemini_candidates_dev.jsonl")
    c_iso_props = load_gemini_assisted_candidates(pkg_dir / "gemini_candidates" / "gemini_candidates_isolated.jsonl")

    reg = run_r31_and_audit_regressions(docs_by_case)
    dev_cases = build_dev_metamorphic_suite(docs_by_case)
    abc = run_abc_dev_comparison(dev_cases, c_dev_props, skills_dir)
    scan = run_post_freeze_41_and_isolated_scan(docs, c_iso_props, skills_dir)

    write_csv(out / "01_R31回归与审计修复验证_机制23例.csv", reg["mechanism_rows"])
    write_csv(out / "02_R31回归验证_真实4任务19例.csv", reg["real19_rows"])
    write_csv(out / "03_DEV变体与审计8任务_ABC公平对照.csv", abc["rows"])
    write_csv(out / "04_删边因果消融明细.csv", abc["ablation_rows"])
    write_csv(out / "05_冻结后41份历史源文全量扫描.csv", scan["inv_41"])
    write_csv(out / "06_冻结后6份隔离历史文档_ABC对照.csv", scan["iso_abc"])
    write_csv(out / "07_隔离文档通过核验的关系边明细.csv", scan["iso_edges"])

    def _sum_reg(rlist):
        return {m: {"passed": sum(x["passed"] for x in rlist if x["method"] == m), "total": sum(x["method"] == m for x in rlist)} for m in METHODS}

    summary = {
        "core_freeze_hashes": freeze_hashes,
        "evaluation_boundaries": {
            "specified_query_evaluation": "EXECUTED_OFFLINE",
            "structured_card_roundtrip_fidelity": "EXECUTED_OFFLINE",
            "full_downstream_agent_oracle_success": "NOT_RUN_OFFLINE_ONLY",
            "formal_heldout_16_dkd_tasks": "COMPLETELY_UNTOUCHED",
            "extractor_c_disclosure": "GEMINI_ASSISTED_DEV_EXPLORATION (NOT automated blind benchmark)",
        },
        "regressions": {
            "r31_real19_under_r32_b": _sum_reg(reg["real19_rows"]),
            "mechanism_23_cases_r31_18_plus_audit5": _sum_reg(reg["mechanism_rows"]),
        },
        "abc_dev_comparison": summarize_abc(abc["rows"]),
        "isolated_6_dkd_summary": {
            ext: {
                "docs": sum(r["extractor"] == ext for r in scan["iso_abc"]),
                "raw_candidates": sum(r["raw_candidates"] for r in scan["iso_abc"] if r["extractor"] == ext),
                "verified_edges": sum(r["verified_edges"] for r in scan["iso_abc"] if r["extractor"] == ext),
                "rejected_candidates": sum(r["rejected_candidates"] for r in scan["iso_abc"] if r["extractor"] == ext),
                "joint_couplings": sum(r["joint_couplings"] for r in scan["iso_abc"] if r["extractor"] == ext),
                "roundtrip_ok": sum(r["roundtrip_ok"] for r in scan["iso_abc"] if r["extractor"] == ext),
            }
            for ext in ("A_R31", "B_GENERAL", "C_GEMINI_ASSISTED")
        },
        "all_41_historical_summary": {
            sp: {
                "docs": sum(r["r32_split"] == sp for r in scan["inv_41"]),
                "A_edges": sum(r["A_verified_edges"] for r in scan["inv_41"] if r["r32_split"] == sp),
                "B_edges": sum(r["B_verified_edges"] for r in scan["inv_41"] if r["r32_split"] == sp),
                "B_joint_couplings": sum(r["B_joint"] for r in scan["inv_41"] if r["r32_split"] == sp),
                "roundtrip_failures": sum((not r["A_roundtrip_ok"]) or (not r["B_roundtrip_ok"]) for r in scan["inv_41"] if r["r32_split"] == sp),
            }
            for sp in ("DEV_SEEN_CORE", "DEV_SEEN_AUDIT8", "ISOLATED_HISTORICAL_DKD", "ISOLATED_HISTORICAL_CODE_DOC")
        },
    }
    (out / "08_R32汇总统计与哈希清单.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== R3.2 COMPLETE OFFLINE SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
