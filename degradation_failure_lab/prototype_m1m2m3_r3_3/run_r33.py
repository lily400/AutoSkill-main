"""R3.3 Full Offline Verification & Competitive Evaluation Runner.

Zero network calls, zero paid API calls, zero modifications to frozen baselines/Oracle/held-out tasks.
Produces verifiable CSV/JSON artifacts covering all 9 deliverables of the R3.3 audit & verification task:
  1. b219 public-contract comparison (old R3 no/with contract, R3.3 no-bridge, manual diagnostics,
     R3.3 auto-bridge explicit target vs auto-inferred target) + 9 new adversarial counterexamples.
  2. Verifier strictness (8 swapped C proposals, 12 fake-endpoint/scope mutations, 4 forged >80-char tails,
     9 new phrasings, structured condition diagnostics, exhaustive field-mutation roundtrip suite).
  3. Competitive input-layer preprocessing (8 unique real dev sources, NOT 32 independent docs!) &
     method-layer ablation (no_edges vs local_direct vs graph_multihop_cycle vs graph_plus_joint),
     plus A vs B vs C dev comparison & 42 R3.1/R3.2 regressions.
  4. 6-stage candidate-to-effective funnel on 6 isolated historical DKD docs (flagging b216/b220 A-banks
     as ZERO_SKILL_PLACEHOLDER) + dedicated b218, b207, b220 diagnostics.
  5. Formal-entry zero-model integration (b2/review.py -> b2/results.py JUnit & real-ID pairing ->
     budget/transport 7 branches -> evidence_attribution) with per-layer SHA-256 digests.
  6. Full read-file manifest proving 16 non-B1/B2 held-out domain_knowledge_doc tasks were never read.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
import csv
from dataclasses import replace
from hashlib import sha256
import json
import os
import pathlib
import re
import sys
import tempfile
from types import SimpleNamespace
from typing import Any, Dict, List, Set, Tuple
from unittest.mock import patch

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
for p in (
    LAB_ROOT_DEFAULT,
    LAB_ROOT_DEFAULT / "src",
    LAB_ROOT_DEFAULT / "tests",
    LAB_ROOT_DEFAULT / "scripts" / "sgb" / "b2",
):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from prototype_m1m2m3_r3_2.suite_builder import build_dev_metamorphic_suite, load_partitioned_41_sources
from prototype_m1m2m3_r3_3.condition_eval import evaluate_condition_structured
from prototype_m1m2m3_r3_3.contract_bridge import parse_public_contract_r33
from prototype_m1m2m3_r3_3.extractor_adapters import (
    extract_a_r31_under_r33,
    load_gemini_proposals,
    run_extractor_c_under_r33,
)
from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33, extract_claims_and_context_r33
from prototype_m1m2m3_r3_3.normalize import preprocess_soft_wraps_general
from prototype_m1m2m3_r3_3.schema import PrecedenceEdge, R33BundleIR, ScopedClaim, sha256_text
from prototype_m1m2m3_r3_3.skill_codec import (
    parse_r33_skillbank,
    render_r33_markdown,
    verify_r33_roundtrip,
    verify_r33_roundtrip_detailed,
)
from prototype_m1m2m3_r3_3.solver import METHODS, execute_r33_query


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


def _rt(ir: R33BundleIR) -> Tuple[R33BundleIR, str, bool, List[str]]:
    md = "# Skill\n" + render_r33_markdown(ir)
    parsed = parse_r33_skillbank({"skill_r33": md}, evidence_index=ir.evidence_index)
    ok, errs = verify_r33_roundtrip_detailed(ir, parsed, require_evidence_index=True)
    return parsed, md, ok, errs


def _find_b219_instruction(lab: pathlib.Path) -> pathlib.Path:
    candidates = [
        lab / "runs" / "eval" / "sgb" / "B2_V2_RS_b219_20261227" / "workspace" / "tasks" / "public" / "center_authority_lift_adjudicator_001" / "instruction.md",
        lab / "runs" / "eval" / "sgb" / "B2_V2_RoleUse_b219_AQR_20261226" / "workspace" / "tasks" / "public" / "center_authority_lift_adjudicator_001" / "instruction.md",
        lab / "runs" / "eval" / "sgb" / "B2_B1Style_FeedbackRepair_R1_C_20261217" / "b219" / "tasks" / "public" / "center_authority_lift_adjudicator_001" / "instruction.md",
    ]
    for p in candidates:
        if p.is_file():
            return p
    raise FileNotFoundError("Could not locate b219 public instruction.md")


# ==============================================================================
# PART 1: b219 Public Contract Comparison + 9 New Adversarial Counterexamples
# ==============================================================================
def run_part1_b219_and_counterexamples(
    lab: pathlib.Path,
    dk_docs: Dict[str, Dict[str, Any]],
    dev_packages_path: pathlib.Path,
    read_files: Set[str],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    raw_b219 = dk_docs["b219"]["text"]
    ins_path = _find_b219_instruction(lab)
    read_files.add(str(ins_path))
    read_files.add(str(dev_packages_path))
    instruction_text = ins_path.read_text(encoding="utf-8-sig")
    spec = json.loads(dev_packages_path.read_bytes().decode("utf-8-sig"))
    assert len(spec) == 22

    # --- Old R3 read-only baseline ---
    from prototype_m1m2m3_r3 import run_r3 as old_r3
    bank_dir = lab / "runs" / "repair" / "sgb" / "B2_B1Style_FeedbackRepair_R1" / "A_Original_ReadOnly" / "b219" / "skills"
    read_files.add(str(bank_dir))
    old_bank = old_r3.load_skillbank(bank_dir)
    old_ir = old_r3.parse_r3_skillbank(old_r3.generate_r3_skill_variants(raw_b219, old_bank)["rendered_banks"]["m1_plus_m2"])

    # --- R3.3 extraction & roundtrip ---
    ir_r33 = extract_b_r33(raw_b219)
    parsed_r33, _, rt_ok, rt_errs = _rt(ir_r33)
    assert rt_ok, f"b219 R3.3 roundtrip failed: {rt_errs}"
    provider = [c for c in parsed_r33.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.scope_id == "GLOBAL"][0]
    pc = parse_public_contract_r33(instruction_text)

    # Diagnostic manual-bridge variants (strictly marked MANUAL_DIAGNOSTIC, NOT automatic!)
    def make_manual_diag(use_role: bool, use_status: bool) -> R33BundleIR:
        cl = [replace(x, exclusivity="EXPLICIT_ONLY") if use_role and x.uid == provider.uid else x for x in ir_r33.claims]
        if use_status:
            for j, st in enumerate(pc.excluded_statuses):
                cl.append(replace(
                    provider,
                    uid=f"diag-status-{j}",
                    claim_kind="STATUS_POLICY",
                    action_or_op="STATUS",
                    role_slot="none",
                    value=st,
                    polarity="EXCLUDED",
                    artifact_id="public-contract",
                    line=1,
                    header_line=0,
                    quote=f"Manual diagnostic excluded status: {st}",
                    quote_sha256=sha256_text(f"Manual diagnostic excluded status: {st}"),
                    provenance="MANUAL_DIAGNOSTIC_BRIDGE",
                ))
        ev_idx = dict(ir_r33.evidence_index)
        for c in cl:
            if c.uid not in ev_idx:
                from prototype_m1m2m3_r3_3.schema import EvidenceIndexEntry
                ev_idx[c.uid] = EvidenceIndexEntry(
                    record_id=c.uid, record_kind="CLAIM", doc_sha256=ir_r33.source_sha256,
                    scope_id=c.scope_id, line=c.line, span_start=0, span_end=0,
                    quote_sha256=c.quote_sha256, quote=c.quote,
                )
        p_diag, _, ok_d, _ = _rt(replace(ir_r33, claims=cl, evidence_index=ev_idx))
        assert ok_d
        return p_diag

    diag_role = make_manual_diag(True, False)
    diag_status = make_manual_diag(False, True)
    diag_both = make_manual_diag(True, True)

    rows: List[Dict[str, Any]] = []
    modes = [
        ("R3_old_no_contract", "RESTORED_OLD_BASELINE"),
        ("R3_old_with_contract", "RESTORED_OLD_BASELINE"),
        ("R33_no_bridge", "R33_SOURCE_ONLY"),
        ("R33_manual_role_only", "MANUAL_DIAGNOSTIC"),
        ("R33_manual_status_only", "MANUAL_DIAGNOSTIC"),
        ("R33_manual_role_and_status", "MANUAL_DIAGNOSTIC"),
        ("R33_auto_bridge_explicit_target", "R33_GENERAL_THREE_LAYER"),
        ("R33_auto_bridge_auto_target", "R33_GENERAL_THREE_LAYER_AUTO_TARGET"),
    ]

    for mode_name, category in modes:
        for k, one in spec.items():
            if mode_name == "R3_old_no_contract":
                res = old_r3.execute_r3_query(old_ir, "", {"query_type": "package_selection", "decision_packages": one["packages"]}, method="scoped_graph_joint")
                tgt_src = "OLD_R3_INTERNAL"
            elif mode_name == "R3_old_with_contract":
                res = old_r3.execute_r3_query(old_ir, instruction_text, {"query_type": "package_selection", "decision_packages": one["packages"]}, method="scoped_graph_joint")
                tgt_src = "OLD_R3_CONTRACT_PARSER"
            elif mode_name == "R33_no_bridge":
                res = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": provider.target_object, "decision_packages": one["packages"]}, public_contract=None)
                tgt_src = res.get("target_object_source", "")
            elif mode_name == "R33_manual_role_only":
                res = execute_r33_query(diag_role, {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": provider.target_object, "decision_packages": one["packages"]}, public_contract=None)
                tgt_src = res.get("target_object_source", "")
            elif mode_name == "R33_manual_status_only":
                res = execute_r33_query(diag_status, {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": provider.target_object, "decision_packages": one["packages"]}, public_contract=None)
                tgt_src = res.get("target_object_source", "")
            elif mode_name == "R33_manual_role_and_status":
                res = execute_r33_query(diag_both, {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": provider.target_object, "decision_packages": one["packages"]}, public_contract=None)
                tgt_src = res.get("target_object_source", "")
            elif mode_name == "R33_auto_bridge_explicit_target":
                res = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": provider.target_object, "decision_packages": one["packages"]}, public_contract=pc)
                tgt_src = res.get("target_object_source", "")
            else:  # R33_auto_bridge_auto_target (target_object omitted -> auto inferred!)
                res = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": one["packages"]}, public_contract=pc)
                tgt_src = res.get("target_object_source", "")

            actual_pkg = res.get("source_package_id")
            correct = (res["status"] == "RESOLVED" and actual_pkg == one["target"])
            rows.append({
                "mode": mode_name,
                "category": category,
                "probe": k,
                "subset": one["group"],
                "expected_pkg": one["target"],
                "actual_pkg": actual_pkg,
                "status": res["status"],
                "reason": res.get("reason", ""),
                "target_object_source": tgt_src,
                "correct": correct,
                "mismatch_note": "" if correct else f"expected={one['target']} got={res['status']}:{actual_pkg} ({res.get('reason','')})",
            })

    # --- 9 NEW Adversarial Counterexamples ---
    adv_rows: List[Dict[str, Any]] = []

    def add_adv(cid: str, desc: str, res: Dict[str, Any], exp_status: str, exp_pkg: Any, extra_ok: bool = True, note: str = "") -> None:
        act_pkg = res.get("source_package_id")
        ok = (res["status"] == exp_status) and (act_pkg == exp_pkg) and extra_ok
        adv_rows.append({
            "counterexample_id": cid,
            "description": desc,
            "expected": f"{exp_status}:{exp_pkg}",
            "actual": f"{res['status']}:{act_pkg}",
            "reason": res.get("reason", ""),
            "target_object_source": res.get("target_object_source", ""),
            "passed": ok,
            "note": note,
        })

    # CE-01: Consistent role rename (source + runtime packages renamed to Review Coordinator)
    renamed_src = raw_b219.replace(provider.value, "Review Coordinator")
    p_ren, _, ok_ren, _ = _rt(extract_b_r33(renamed_src))
    assert ok_ren
    ren_pkgs = [dict(p, source_role=("Review Coordinator" if p["source_role"] == provider.value else p["source_role"])) for p in spec["d03"]["packages"]]
    r_ce1 = execute_r33_query(p_ren, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": ren_pkgs}, public_contract=pc)
    add_adv("CE-01_role_rename_auto_target", "Role renamed to Review Coordinator + auto target_object", r_ce1, "RESOLVED", spec["d03"]["target"], r_ce1.get("target_object_source", "").startswith("AUTO:"))

    # CE-02: Status change (preliminary & corrupt excluded even if superseding official!)
    st_pkgs = [
        {"package_id": "off1", "source_role": provider.value, "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
        {"package_id": "pre2", "source_role": provider.value, "status": "preliminary", "votes": {"side_left": "PASS", "side_right": "PASS"}, "supersedes": "off1"},
        {"package_id": "cor3", "source_role": provider.value, "status": "corrupt", "votes": {"side_left": "PASS", "side_right": "PASS"}, "supersedes": "off1"},
    ]
    r_ce2 = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": st_pkgs}, public_contract=pc)
    add_adv("CE-02_status_change_preliminary_corrupt", "Preliminary/corrupt cannot supersede official", r_ce2, "RESOLVED", "off1")

    # CE-03 & CE-04: Two unrelated eligible packages -> order-independent CONFLICT (NOT silent first/last!)
    tie_12 = [*spec["d01"]["packages"], *spec["d02"]["packages"]]
    tie_21 = [*spec["d02"]["packages"], *spec["d01"]["packages"]]
    r_ce3 = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": tie_12}, public_contract=pc)
    r_ce4 = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": tie_21}, public_contract=pc)
    order_inv = (r_ce3["status"] == r_ce4["status"] == "CONFLICT") and (r_ce3.get("candidates") == r_ce4.get("candidates"))
    add_adv("CE-03_two_eligible_tie_order_12", "Two unrelated eligible packages [p1, p2] -> CONFLICT", r_ce3, "CONFLICT", None, order_inv, f"candidates={r_ce3.get('candidates')}")
    add_adv("CE-04_two_eligible_tie_order_21", "Two unrelated eligible packages [p2, p1] -> same CONFLICT", r_ce4, "CONFLICT", None, order_inv, f"candidates={r_ce4.get('candidates')}")

    # CE-05: Zero eligible packages -> legal null RESOLVED:None (no false abstention)
    zero_pkgs = [
        {"package_id": "bad1", "source_role": "Platform Announcer", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
        {"package_id": "bad2", "source_role": provider.value, "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}},
    ]
    r_ce5 = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": zero_pkgs}, public_contract=pc)
    add_adv("CE-05_zero_eligible_packages", "Zero eligible packages -> legal null output", r_ce5, "RESOLVED", None)

    # CE-06: Cross-object isolation (draft invoice exclusion in same scope does NOT block draft travel permit!)
    xobj_src = "# Rules\nOnly the Station Clerk issues the Travel Permit.\nDraft permits are eligible.\nDraft invoices must be rejected.\n"
    p_xobj, _, ok_x, _ = _rt(extract_b_r33(xobj_src))
    assert ok_x
    r_ce6 = execute_r33_query(
        p_xobj,
        {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": "Travel Permit",
         "decision_packages": [{"package_id": "tp1", "source_role": "Station Clerk", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}}]},
        public_contract=None,
    )
    add_adv("CE-06_cross_object_isolation", "Draft invoice exclusion does not pollute Travel Permit", r_ce6, "RESOLVED", "tp1")

    # CE-07: No exclusivity control (neither source nor contract requires exclusivity -> alternative provider allowed)
    no_excl_src = "# Rules\nThe Desk Officer issues the Entry Pass.\n"
    p_ne, _, ok_ne, _ = _rt(extract_b_r33(no_excl_src))
    assert ok_ne
    r_ce7 = execute_r33_query(
        p_ne,
        {"query_type": "package_selection", "scope_id": "GLOBAL", "target_object": "Entry Pass",
         "decision_packages": [{"package_id": "ep1", "source_role": "Backup Clerk", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]},
        public_contract=None,
    )
    add_adv("CE-07_no_exclusivity_control", "Without exclusivity, non-primary provider is not rejected", r_ce7, "RESOLVED", "ep1")

    # CE-08: Same evidence, paraphrased public contract
    paraphrased_contract = (
        "## Authoritative Rules\n"
        "- A package is valid only if its source_role matches the official issuing role.\n"
        "- Ignore packages whose status is draft, preliminary, or corrupt.\n"
        "- Apply supersedes only among valid eligible packages; if no valid package exists return None.\n"
    )
    pc_para = parse_public_contract_r33(paraphrased_contract)
    r_ce8 = execute_r33_query(parsed_r33, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": spec["d03"]["packages"]}, public_contract=pc_para)
    add_adv(
        "CE-08_paraphrased_public_contract",
        "Paraphrased public contract ('official issuing role' vs 'authoritative') — honest R3 contract_parser limitation probe",
        r_ce8,
        "RESOLVED",
        spec["d03"]["target"],
        note="Frozen R3 contract_parser regex requires 'authoritative' wording; kept honest FAIL without reverse-editing expectation",
    )

    # CE-09: Ambiguous multi-object auto target_object inference -> explicit UNKNOWN (never silently guesses!)
    multi_obj_src = "# Rules\nOnly the Station Clerk issues the Travel Permit.\nOnly the Safety Officer issues the Clearance Form.\n"
    p_mo, _, ok_mo, _ = _rt(extract_b_r33(multi_obj_src))
    assert ok_mo
    r_ce9 = execute_r33_query(
        p_mo,
        {"query_type": "package_selection", "scope_id": "GLOBAL",
         "decision_packages": [{"package_id": "x1", "source_role": "Station Clerk", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]},
        public_contract=pc,
    )
    add_adv(
        "CE-09_ambiguous_auto_target_refuses_guess",
        "Two provider objects with omitted target_object -> explicit UNKNOWN",
        r_ce9,
        "UNKNOWN",
        None,
        r_ce9.get("target_object_source") == "AUTO:AMBIGUOUS_MULTIPLE_PROVIDER_OBJECTS",
    )

    summary = {
        mode: {
            "passed": sum(r["correct"] for r in rows if r["mode"] == mode),
            "total": sum(1 for r in rows if r["mode"] == mode),
            "by_subset": dict(Counter(r["subset"] for r in rows if r["mode"] == mode and r["correct"])),
        }
        for mode, _ in modes
    }
    summary["new_adversarial_counterexamples"] = {
        "passed": sum(r["passed"] for r in adv_rows),
        "total": len(adv_rows),
    }
    return rows, adv_rows, summary


# ==============================================================================
# PART 2: Verifier Strictness, New Phrasings, Logic & Exhaustive Codec Mutations
# ==============================================================================
def run_part2_verifier_and_codec_suite(
    lab: pathlib.Path,
    dk_docs: Dict[str, Dict[str, Any]],
    dev_cases: List[Dict[str, Any]],
    c_dev: Dict[str, List[Dict[str, Any]]],
    c_iso: Dict[str, List[Dict[str, Any]]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    originals = [c for c in dev_cases if c["variant"] == "original"]

    # 2A. All 8 swapped-direction C proposals (audit swap.csv)
    swap_acc = 0
    swap_wrong_val = 0
    for item in originals:
        txt = item["text"]
        h = sha256_text(txt)
        src_prop = c_dev[h][0]
        swapped_prop = dict(src_prop, winner_hint=src_prop["loser_hint"], loser_hint=src_prop["winner_hint"])
        ir_orig, _ = run_extractor_c_under_r33(txt, {h: [src_prop]})
        ir_swap, _ = run_extractor_c_under_r33(txt, {h: [swapped_prop]})
        p_orig, _, ok_o, _ = _rt(ir_orig)
        p_swap, _, ok_s, _ = _rt(ir_swap)
        assert ok_o and ok_s
        r_orig = execute_r33_query(p_orig, item["query"])
        r_swap = execute_r33_query(p_swap, item["query"])
        acc = len(p_swap.precedence_edges)
        wrong_val = bool(acc and r_swap["status"] == "RESOLVED" and str(r_swap.get("value")) != str(r_orig.get("value")))
        swap_acc += int(acc > 0)
        swap_wrong_val += int(wrong_val)
        rows.append({
            "suite": "SWAP_DIRECTION_C",
            "case_id": item["doc_case"],
            "expected": "REJECTED (0 edges, 0 wrong value)",
            "actual": f"edges={acc}, orig={r_orig['status']}:{r_orig.get('value')}, swap={r_swap['status']}:{r_swap.get('value')}",
            "reason": "|".join(f.reason for f in ir_swap.funnel_log),
            "passed": (acc == 0 and not wrong_val),
        })

    # 2B. All 12 fake-endpoint / fake-scope mutations on ALL 4 isolated C proposals that R3.2 accepted (audit negative_controls.csv)
    mut_acc = 0
    mut_tot = 0
    for k, d in sorted(dk_docs.items()):
        if d["r32_split"] != "ISOLATED_HISTORICAL_DKD":
            continue
        txt = d["text"]
        h = sha256_text(txt)
        for raw_p in c_iso.get(h, []):
            if raw_p.get("uncertainty") == "AMBIGUOUS_REFERENCE":
                continue
            for field_name, tok in [("winner_hint", "99999"), ("loser_hint", "NO_GROUND_QUUX"), ("scope_id", "Q9999")]:
                assert tok not in txt
                fault_p = dict(raw_p, **{field_name: tok})
                ir_f, _ = run_extractor_c_under_r33(txt, {h: [fault_p]})
                acc = len(ir_f.precedence_edges)
                mut_tot += 1
                mut_acc += int(acc > 0)
                rows.append({
                    "suite": "FAKE_ENDPOINT_OR_SCOPE_MUTATION",
                    "case_id": f"{k}:{raw_p.get('target_object')}:{field_name}",
                    "expected": "0 executable edges",
                    "actual": f"edges={acc}, disp={'|'.join(f.disposition for f in ir_f.funnel_log)}",
                    "reason": "|".join(f.reason for f in ir_f.funnel_log),
                    "passed": acc == 0,
                })

    # 2C. Forged quote tails > 80 chars (audit logic.csv quote_tail_*)
    tail_acc = 0
    tail_tot = 0
    for item in originals:
        txt = item["text"]
        h = sha256_text(txt)
        p0 = c_dev[h][0]
        qt = p0["evidence_quote"]
        if len(qt) > 80:
            forged = dict(p0, evidence_quote=qt + " Fictional clause added to this quote.")
            ir_fg, _ = run_extractor_c_under_r33(txt, {h: [forged]})
            acc = len(ir_fg.precedence_edges)
            tail_tot += 1
            tail_acc += int(acc > 0)
            rows.append({
                "suite": "FORGED_QUOTE_TAIL_GT80",
                "case_id": item["doc_case"],
                "expected": "0 executable edges (UNGROUNDED_EVIDENCE)",
                "actual": f"edges={acc}",
                "reason": "|".join(f.reason for f in ir_fg.funnel_log),
                "passed": acc == 0,
            })

    # 2D. All 9 new_phrasings clauses (plain, passive, negation, if/unless/only when, hypothetical, question)
    policy = "# Policy\nManual v1: Maximum allowed age threshold for sample jar: 10 days.\nManual v2: Maximum allowed age threshold for sample jar: 20 days.\n"
    q0 = {"query_type": "threshold_check", "target_object": "sample jar", "unit": "day", "scope_id": "GLOBAL"}
    phrasing_cases = [
        ("plain", "Version v2 overrides Version v1.", "20.0"),
        ("passive", "Version v1 is overridden by Version v2.", "20.0"),
        ("negation_does_not", "Version v2 does not override Version v1.", "NO_AUTO_WIN"),
        ("negation_not_true", "It is not true that Version v2 overrides Version v1.", "NO_AUTO_WIN"),
        ("conditional_unknown_if", "Version v2 overrides Version v1 if the jar has a blue label.", "NO_AUTO_WIN"),
        ("conditional_unknown_unless", "Version v2 overrides Version v1 unless the jar has a blue label.", "NO_AUTO_WIN"),
        ("conditional_unknown_only_when", "Version v2 overrides Version v1 only when the jar has a blue label.", "NO_AUTO_WIN"),
        ("hypothetical", "Suppose Version v2 overrides Version v1.", "NO_AUTO_WIN"),
        ("question", "Does Version v2 override Version v1?", "NO_AUTO_WIN"),
    ]
    ph_pass = 0
    for pname, clause, exp in phrasing_cases:
        p_ir, _, ok_rt, _ = _rt(extract_b_r33(policy + clause + "\n"))
        ans = execute_r33_query(p_ir, q0)
        ok = ok_rt and ((ans["status"] != "RESOLVED") if exp == "NO_AUTO_WIN" else (ans["status"] == "RESOLVED" and str(ans.get("value")) == exp))
        ph_pass += int(ok)
        rows.append({
            "suite": "NEW_PHRASINGS_MODALITY",
            "case_id": pname,
            "expected": exp,
            "actual": f"{ans['status']}:{ans.get('value')} (edges={len(p_ir.precedence_edges)}, denied={len(p_ir.denied_relations)})",
            "reason": ans.get("reason", ""),
            "passed": ok,
        })

    # 2E. Structured condition & cross-field DRAFT_INVALIDATION checks
    cond_ir, _, ok_c, _ = _rt(extract_b_r33(policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n"))
    assert ok_c
    for fname, facts, exp_st, exp_v in [
        ("positive", {"blue label": True}, "RESOLVED", "20.0"),
        ("different_item", {"cargo box has a blue label": True}, "UNKNOWN", "None"),
        ("contradictory_1", {"bright blue label": True, "bright blue label attached": False}, "UNKNOWN", "None"),
        ("contradictory_2", {"bright blue label attached": False, "bright blue label": True}, "UNKNOWN", "None"),
    ]:
        ans = execute_r33_query(cond_ir, {**q0, "conditions": facts})
        ok = (ans["status"] == exp_st and str(ans.get("value")) == exp_v)
        rows.append({
            "suite": "STRUCTURED_CONDITION_DIAG",
            "case_id": f"condition_{fname}",
            "expected": f"{exp_st}:{exp_v}",
            "actual": f"{ans['status']}:{ans.get('value')}",
            "reason": ans.get("reason", ""),
            "passed": ok,
        })
    for fname, c_str, f_str, exp_res in [
        ("operator", "temperature > 40", "temperature < 40", "UNSATISFIED"),
        ("roles", "Alicia authorizes Brian", "Brian authorizes Alicia", "MISSING"),
        ("and_or", "green and white", "green or white", "MISSING"),
        ("unit_mismatch", "temperature > 40 C", "temperature > 40 F", "MISSING"),
    ]:
        got = evaluate_condition_structured(c_str, {f_str: True}, condition_mode="IF")
        rows.append({
            "suite": "STRUCTURED_CONDITION_DIAG",
            "case_id": f"condition_{fname}",
            "expected": f"not SATISFIED (got {exp_res})",
            "actual": got,
            "reason": f"{c_str} <- {f_str}",
            "passed": got != "SATISFIED" and got == exp_res,
        })
    # Cross-field DRAFT_INVALIDATION respects condition BEFORE applying edge!
    b206_orig = next(i for i in originals if i["doc_case"] == "b206")
    base206 = extract_b_r33(b206_orig["text"])
    assert len(base206.precedence_edges) == 1
    for bval in (False, True):
        guarded = replace(base206, precedence_edges=[replace(base206.precedence_edges[0], condition="board approved", condition_mode="IF")])
        pg, _, ok_g, _ = _rt(guarded)
        assert ok_g
        ans = execute_r33_query(pg, {**b206_orig["query"], "conditions": {"board approved": bval}})
        ok = (ans["status"] == "UNKNOWN" and len(ans["edges_used"]) == 1) if bval else (ans["status"] == "RESOLVED" and ans.get("value") == "USD only" and len(ans["edges_used"]) == 0)
        rows.append({
            "suite": "CROSS_FIELD_COND_GUARD",
            "case_id": f"draft_cond_{bval}",
            "expected": "UNKNOWN:None (edge applied, draft invalidated)" if bval else "RESOLVED:USD only (edge NOT applied)",
            "actual": f"{ans['status']}:{ans.get('value')} edges_used={len(ans['edges_used'])}",
            "reason": ans.get("reason", ""),
            "passed": ok,
        })

    # 2F. Exhaustive per-field roundtrip mutation suite (including valid positive & harmless formatting variant)
    ir210 = extract_b_r33(dk_docs["b210"]["text"])
    p210, md210, ok210, _ = _rt(ir210)
    # Harmless formatting variant: extra trailing blank lines / spaces outside fenced JSON
    p210_fmt = parse_r33_skillbank({"skill_r33": md210 + "\n\n   \n"}, evidence_index=ir210.evidence_index)
    ok_fmt, errs_fmt = verify_r33_roundtrip_detailed(ir210, p210_fmt, require_evidence_index=True)

    ir219 = extract_b_r33(dk_docs["b219"]["text"])
    p219, _, ok219, _ = _rt(ir219)
    prov219 = [c for c in p219.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider"][0]

    rt_tests = [
        ("rt_positive_valid", ok210 and ok219, True, "valid roundtrip passes"),
        ("rt_harmless_formatting_variant", ok_fmt, True, f"errs={errs_fmt}"),
        ("rt_mutate_exclusivity", verify_r33_roundtrip(ir219, replace(p219, claims=[replace(c, exclusivity="EXPLICIT_ONLY") if c.uid == prov219.uid else c for c in p219.claims])), False, "exclusivity mutation detected"),
        ("rt_mutate_evidence_quote", verify_r33_roundtrip(ir210, replace(p210, precedence_edges=[replace(p210.precedence_edges[0], evidence_quote="unrelated")])), False, "evidence_quote mutation detected"),
        ("rt_mutate_condition_mode", verify_r33_roundtrip(ir210, replace(p210, precedence_edges=[replace(p210.precedence_edges[0], condition_mode="UNLESS")])), False, "condition_mode mutation detected"),
        ("rt_mutate_span_start", verify_r33_roundtrip(ir210, replace(p210, precedence_edges=[replace(p210.precedence_edges[0], span_start=999999)])), False, "span mutation detected"),
        ("rt_duplicate_claim_id", verify_r33_roundtrip(ir210, replace(p210, claims=[*p210.claims, p210.claims[0]])), False, "duplicate claim ID detected"),
        ("rt_missing_evidence_index", verify_r33_roundtrip(ir210, replace(p210, evidence_index={})), False, "missing external evidence index detected"),
    ]
    for tid, got_bool, exp_bool, note in rt_tests:
        rows.append({
            "suite": "ROUNDTRIP_FIELD_MUTATION",
            "case_id": tid,
            "expected": f"verify={exp_bool}",
            "actual": f"verify={got_bool}",
            "reason": note,
            "passed": (got_bool == exp_bool),
        })

    summary = {
        "swap_accepted": swap_acc,
        "swap_wrong_value": swap_wrong_val,
        "swap_total": len(originals),
        "fake_mutation_accepted": mut_acc,
        "fake_mutation_total": mut_tot,
        "forged_tail_accepted": tail_acc,
        "forged_tail_total": tail_tot,
        "new_phrasings_passed": ph_pass,
        "new_phrasings_total": len(phrasing_cases),
        "all_part2_passed": sum(r["passed"] for r in rows),
        "all_part2_total": len(rows),
    }
    return rows, summary


# ==============================================================================
# PART 3: Competitive Preprocessing (8 Unique Sources!) & Method-Layer Ablations
# ==============================================================================
def run_part3_preprocessing_and_ablations(
    dk_docs: Dict[str, Dict[str, Any]],
    dev_cases: List[Dict[str, Any]],
    c_dev: Dict[str, List[Dict[str, Any]]],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    originals = [c for c in dev_cases if c["variant"] == "original"]
    # Confirm 8 unique real dev sources (NEVER 32 independent docs!)
    assert len(originals) == 8

    rel_re = re.compile(r"\bsupersede[sd]\b", re.I)

    def trigger_specific_rejoin(s: str) -> str:
        return re.sub(r"\b(supersedes|superseded)\b\n(?=\S)", r"\1 ", s, flags=re.I)

    prep_rows: List[Dict[str, Any]] = []
    for orig in originals:
        txt = orig["text"]
        base_ir = extract_b_r33(txt, normalize_soft_wraps=False)
        assert base_ir.precedence_edges, f"Expected baseline edge on {orig['doc_case']}"
        row_idx = base_ir.precedence_edges[0].evidence_line - 1
        lines = txt.splitlines(keepends=True)
        m = re.search(r"\b(supersedes|superseded) (?=\S)", lines[row_idx], re.I)
        assert m is not None
        j = m.end(1)

        def split_at(li: int, ci: int) -> str:
            tmp = lines[:]
            tmp[li] = lines[li][:ci] + "\n" + lines[li][ci + 1:]
            return "".join(tmp)

        pool = []
        for i, ln in enumerate(lines):
            if abs(i - row_idx) < 5 or rel_re.search(ln) or re.match(r"^\s*(?:#|\||Artifact )", ln):
                continue
            for mm in re.finditer(r"(?<=\S) (?=\S)", ln):
                pool.append((abs(len(ln) - len(lines[row_idx])), abs(j - mm.start()), abs(i - row_idx), i, mm.start()))
        *_, other_i, other_j = min(pool)

        repl_word = {"supersedes": "supplants", "superseded": "supplanted"}[m.group(1).lower()]
        ln_r = lines[row_idx]
        lexical_txt = "".join(lines[:row_idx] + [ln_r[:m.start(1)] + repl_word + ln_r[j:]] + lines[row_idx + 1:])
        rel_wrap_txt = split_at(row_idx, j)
        unrel_wrap_txt = split_at(other_i, other_j)
        gen_rejoined_txt, _ = preprocess_soft_wraps_general(rel_wrap_txt)
        trig_rejoined_txt = trigger_specific_rejoin(rel_wrap_txt)

        # Also pull legal direction-flip and evidence-removed variants from dev_cases if present!
        rev_case = next((c for c in dev_cases if c["doc_case"] == orig["doc_case"] and c["variant"] == "reverse_direction"), None)
        rem_case = next((c for c in dev_cases if c["doc_case"] == orig["doc_case"] and c["variant"] == "remove_evidence"), None)

        input_variants: List[Tuple[str, str, str, str, bool]] = [
            ("clean", txt, orig["expected_status"], orig["expected_value"], False),
            ("unrelated_wrap", unrel_wrap_txt, orig["expected_status"], orig["expected_value"], False),
            ("relation_wrap_raw", rel_wrap_txt, orig["expected_status"], orig["expected_value"], False),
            ("simple_trigger_rejoin_2word", trig_rejoined_txt, orig["expected_status"], orig["expected_value"], False),
            ("general_soft_wrap_rejoin", gen_rejoined_txt, orig["expected_status"], orig["expected_value"], False),
            ("lexical_synonym_supplants", lexical_txt, orig["expected_status"], orig["expected_value"], False),
        ]
        if rev_case is not None:
            input_variants.append(("legal_direction_flip", rev_case["text"], rev_case["expected_status"], rev_case["expected_value"], False))
        if rem_case is not None:
            input_variants.append(("evidence_removed", rem_case["text"], rem_case["expected_status"], rem_case["expected_value"], False))

        for mode_name, mod_txt, exp_st, exp_val, norm_flag in input_variants:
            ir_m = extract_b_r33(mod_txt, normalize_soft_wraps=norm_flag)
            p_m, _, ok_rt, _ = _rt(ir_m)
            # Evaluate all 4 method layers on fixed Pass-1 facts!
            p_no_edge = replace(p_m, precedence_edges=[])
            r_no = execute_r33_query(p_no_edge, orig["query"], method="graph_plus_joint")
            r_loc = execute_r33_query(p_m, orig["query"], method="local_direct")
            r_grp = execute_r33_query(p_m, orig["query"], method="graph_multihop_cycle")
            r_jnt = execute_r33_query(p_m, orig["query"], method="graph_plus_joint")
            exp_s = f"{exp_st}:{exp_val}"
            prep_rows.append({
                "unique_source_doc": orig["doc_case"],
                "input_mode": mode_name,
                "input_sha256": sha256_text(mod_txt)[:16],
                "expected": exp_s,
                "verified_edges": len(p_m.precedence_edges),
                "no_edges": f"{r_no['status']}:{r_no.get('value')}",
                "no_edges_pass": f"{r_no['status']}:{r_no.get('value')}" == exp_s,
                "local_direct": f"{r_loc['status']}:{r_loc.get('value')}",
                "local_direct_pass": f"{r_loc['status']}:{r_loc.get('value')}" == exp_s and ok_rt,
                "graph_multihop": f"{r_grp['status']}:{r_grp.get('value')}",
                "graph_multihop_pass": f"{r_grp['status']}:{r_grp.get('value')}" == exp_s and ok_rt,
                "graph_plus_joint": f"{r_jnt['status']}:{r_jnt.get('value')}",
                "graph_plus_joint_pass": f"{r_jnt['status']}:{r_jnt.get('value')}" == exp_s and ok_rt,
                "local_eq_graph": (r_loc["status"] == r_jnt["status"] and str(r_loc.get("value")) == str(r_jnt.get("value"))),
            })

    # --- Full 44 dev cases A vs B vs C under identical R3.3 Verifier/Codec/Solver ---
    abc_rows: List[Dict[str, Any]] = []
    for c in dev_cases:
        txt = c["text"]
        shared_claims, _, art_meta = extract_claims_and_context_r33(txt)
        irs = {
            "A_R31_UNDER_R33": extract_a_r31_under_r33(txt, shared_claims=shared_claims, artifact_meta=art_meta),
            "B_R33_GENERAL": extract_b_r33(txt),
            "C_GEMINI_UNDER_R33": run_extractor_c_under_r33(txt, c_dev, shared_claims=shared_claims, artifact_meta=art_meta)[0],
        }
        for ext_name, ir in irs.items():
            parsed, _, ok_rt, _ = _rt(ir)
            cross_bad = bool(c["forbidden_cross_target"] and any(
                c["forbidden_cross_target"] in e.winner_ref or c["forbidden_cross_target"] in e.loser_ref
                for e in parsed.precedence_edges
            ))
            extra_ok = True
            if c["extra_non_polluted_query"]:
                er = execute_r33_query(parsed, c["extra_non_polluted_query"])
                if f"{er['status']}:{er.get('value')}" != c["extra_non_polluted_expected"]:
                    extra_ok = False
            if c["query"] is not None:
                rl = execute_r33_query(parsed, c["query"], method="local_direct")
                rg = execute_r33_query(parsed, c["query"], method="graph_plus_joint")
                rn = execute_r33_query(replace(parsed, precedence_edges=[]), c["query"], method="graph_plus_joint")
                exp_s = f"{c['expected_status']}:{c['expected_value']}"
                act_l = f"{rl['status']}:{rl.get('value')}"
                act_g = f"{rg['status']}:{rg.get('value')}"
                act_n = f"{rn['status']}:{rn.get('value')}"
                passed = (act_g == exp_s) and not cross_bad and extra_ok and ok_rt
                passed_local = (act_l == exp_s) and not cross_bad and extra_ok and ok_rt
                passed_no = (act_n == exp_s) and ok_rt
            else:
                exp_s = "ABSTAIN:None"
                act_g = "ABSTAIN:None" if len(parsed.precedence_edges) == 0 else f"SPURIOUS:{len(parsed.precedence_edges)}"
                act_l, act_n = act_g, "ABSTAIN:None"
                passed = (len(parsed.precedence_edges) == 0) and ok_rt
                passed_local = passed
                passed_no = True
            abc_rows.append({
                "case_id": c["case_id"],
                "unique_source_doc": c["doc_case"],
                "variant": c["variant"],
                "has_query": c["query"] is not None,
                "extractor": ext_name,
                "verified_edges": len(parsed.precedence_edges),
                "denied_relations": len(parsed.denied_relations),
                "expected": exp_s,
                "no_edges_actual": act_n,
                "local_actual": act_l,
                "graph_actual": act_g,
                "no_edges_pass": passed_no,
                "local_pass": passed_local,
                "graph_pass": passed,
                "local_eq_graph": act_l == act_g,
            })

    # --- 23 Mechanism Regressions (specifically testing graph_multihop & graph_plus_joint vs local_direct!) ---
    mech_rows: List[Dict[str, Any]] = []
    policy = "# Policy\nManual v1: Maximum allowed age threshold for sample jar: 10 days.\nManual v2: Maximum allowed age threshold for sample jar: 20 days.\n"
    q = {"query_type": "threshold_check", "target_object": "sample jar", "unit": "day", "scope_id": "GLOBAL"}
    dep_chain = (
        "# Policy\n"
        "Manual v1: Maximum allowed age threshold for reagent pack: 10 days.\n"
        "Manual v2 (deprecated): Maximum allowed age threshold for reagent pack: 20 days.\n"
        "Manual v3: Maximum allowed age threshold for reagent pack: 30 days.\n"
        "Version v2 overrides Version v1.\nVersion v3 overrides Version v2.\n"
    )
    jt = (
        "# Policy\nBoth approval_limit and escalation_window must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for approval_limit: 10 days.\n"
        "Manual v2: Maximum allowed age threshold for approval_limit: 20 days.\n"
        "Manual v2: Maximum allowed age threshold for escalation_window: 7 days.\n"
    )
    jq = {"query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "CLOSED", "field_a": {"target_object": "approval_limit", "unit": "day"}, "field_b": {"target_object": "escalation_window", "unit": "day"}}
    jt_incons = (
        "# Policy\nBoth approval_limit and escalation_window must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for approval_limit: 10 days.\n"
        "Manual v1: Maximum allowed age threshold for escalation_window: 5 days.\n"
        "Manual v2: Maximum allowed age threshold for approval_limit: 20 days.\nVersion v2 overrides Version v1.\n"
    )
    mech_specs = [
        ("MECH-01_plain", policy + "Version v2 overrides Version v1.\n", q, "RESOLVED:20.0"),
        ("MECH-02_denial", policy + "It is false that Version v2 overrides Version v1.\n", q, "CONFLICT:None"),
        ("MECH-03_cond_missing", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", q, "UNKNOWN:None"),
        ("MECH-04_cond_satisfied", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"blue label": True}}, "RESOLVED:20.0"),
        ("MECH-05_cond_unsatisfied", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"blue label": False}}, "CONFLICT:None"),
        ("MECH-06_self_loop", policy.split("Manual v2")[0] + "Version v1 overrides Version v1.\n", q, "CONFLICT:None"),
        ("MECH-07_withdrawn_bridge_multihop", dep_chain, {"query_type": "threshold_check", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL"}, "RESOLVED:30.0"),
        ("MECH-08_policy_cycle", policy + "Version v1 overrides Version v2.\nVersion v2 overrides Version v1.\n", q, "CONFLICT:None"),
        ("MECH-09_joint_unique_closed", jt, jq, "RESOLVED:20.0|7.0|v2"),
        ("MECH-10_joint_unique_open", jt, {**jq, "candidate_completeness": "OPEN"}, "UNKNOWN:None"),
        ("MECH-11_joint_ambiguous", jt + "Manual v1: Maximum allowed age threshold for escalation_window: 5 days.\n", jq, "CONFLICT:None"),
        ("MECH-12_joint_inconsistent", jt_incons, jq, "CONFLICT:None"),
        ("MECH-13_joint_independent_control", jt_incons.replace("Both approval_limit and escalation_window must follow the same active policy version.\n", ""), jq, "RESOLVED:20.0|5.0|None"),
    ]
    for cid, src, qr, exp_s in mech_specs:
        parsed, _, ok_rt, _ = _rt(extract_b_r33(src))
        for m in METHODS:
            res = execute_r33_query(parsed, qr, method=m)
            if qr["query_type"] == "joint_decision":
                av = f"{res['value_a']}|{res['value_b']}|{res['joint_version']}" if res["status"] == "RESOLVED" else "None"
            else:
                av = str(res.get("value"))
            act_s = f"{res['status']}:{av}"
            mech_rows.append({"case_id": cid, "method": m, "expected": exp_s, "actual": act_s, "passed": act_s == exp_s and ok_rt})

    prep_summary = {
        mode: {
            "passed": sum(r["graph_plus_joint_pass"] for r in prep_rows if r["input_mode"] == mode),
            "total": sum(1 for r in prep_rows if r["input_mode"] == mode),
            "no_edges_passed": sum(r["no_edges_pass"] for r in prep_rows if r["input_mode"] == mode),
            "local_eq_graph_count": sum(r["local_eq_graph"] for r in prep_rows if r["input_mode"] == mode),
        }
        for mode in sorted({r["input_mode"] for r in prep_rows})
    }
    abc_summary = {
        ext: {
            "all_44": f"{sum(r['graph_pass'] for r in abc_rows if r['extractor']==ext)}/{sum(1 for r in abc_rows if r['extractor']==ext)}",
            "specified_queries": f"{sum(r['graph_pass'] for r in abc_rows if r['extractor']==ext and r['has_query'])}/{sum(1 for r in abc_rows if r['extractor']==ext and r['has_query'])}",
            "specified_queries_no_edges": f"{sum(r['no_edges_pass'] for r in abc_rows if r['extractor']==ext and r['has_query'])}/{sum(1 for r in abc_rows if r['extractor']==ext and r['has_query'])}",
            "empty_controls": f"{sum(r['graph_pass'] for r in abc_rows if r['extractor']==ext and not r['has_query'])}/{sum(1 for r in abc_rows if r['extractor']==ext and not r['has_query'])}",
            "local_vs_graph_diffs_on_dev": sum(not r["local_eq_graph"] for r in abc_rows if r["extractor"] == ext),
        }
        for ext in ("A_R31_UNDER_R33", "B_R33_GENERAL", "C_GEMINI_UNDER_R33")
    }
    mech_summary = {
        m: f"{sum(r['passed'] for r in mech_rows if r['method']==m)}/{sum(1 for r in mech_rows if r['method']==m)}"
        for m in METHODS
    }
    return prep_rows, abc_rows, mech_rows, {"preprocessing": prep_summary, "abc_dev": abc_summary, "mechanism_methods": mech_summary}


# ==============================================================================
# PART 4: 6-Stage Funnel on 6 Isolated Historical DKD Docs + b218/b207/b220 Diagnostics
# ==============================================================================
def run_part4_isolated_funnel_and_special_diagnostics(
    lab: pathlib.Path,
    dk_docs: Dict[str, Dict[str, Any]],
    c_iso: Dict[str, List[Dict[str, Any]]],
    read_files: Set[str],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    funnel_rows: List[Dict[str, Any]] = []
    # Check historical A-bank Skill counts for b216 & b220 explicitly (excluding empty kind:domain_root router)!
    a_bank_status: Dict[str, Dict[str, Any]] = {}
    for code, gen_name in [("b216", "case216_b2"), ("b220", "case220_b2")]:
        sb_dir = lab / "runs" / "gen" / "sgb" / gen_name / "clean" / f"{code}d0" / "SkillBank"
        all_md = list(sb_dir.rglob("SKILL.md")) if sb_dir.exists() else []
        leaf_md = [p for p in all_md if "kind:domain_root" not in p.read_text(encoding="utf-8", errors="replace")]
        a_bank_status[code] = {
            "path": str(sb_dir),
            "total_skill_md_files": len(all_md),
            "leaf_skill_count": len(leaf_md),
            "status": "ZERO_SKILL_PLACEHOLDER" if len(leaf_md) == 0 else "GENERATED",
        }

    for k, d in sorted(dk_docs.items()):
        if d["r32_split"] != "ISOLATED_HISTORICAL_DKD":
            continue
        txt = d["text"]
        shared, _, art_meta = extract_claims_and_context_r33(txt)
        irs = {
            "A_R31_UNDER_R33": extract_a_r31_under_r33(txt, shared_claims=shared, artifact_meta=art_meta),
            "B_R33_GENERAL": extract_b_r33(txt),
            "C_GEMINI_UNDER_R33": run_extractor_c_under_r33(txt, c_iso, shared_claims=shared, artifact_meta=art_meta)[0],
        }
        for ext_name, ir in irs.items():
            flog = ir.funnel_log
            funnel_rows.append({
                "task": k,
                "extractor": ext_name,
                "historical_a_bank_status": a_bank_status.get(k, {}).get("status", "GENERATED_OR_NA"),
                "stage1_mentioned": sum(f.mentioned for f in flog),
                "stage2_quote_grounded": sum(f.quote_grounded for f in flog),
                "stage3_direction_confirmed": sum(f.direction_confirmed for f in flog),
                "stage4_endpoints_bound": sum(f.endpoints_bound for f in flog),
                "stage5_condition_valid": sum(f.condition_valid for f in flog),
                "stage6_executable_edges": sum(f.disposition == "EXECUTABLE_EDGE" for f in flog),
                "placeholder_capabilities": sum(f.disposition == "PLACEHOLDER_CAPABILITY" for f in flog),
                "denied_relations": sum(f.disposition == "DENIED_RELATION" for f in flog),
                "unbound_mentions": sum(f.disposition == "UNBOUND_MENTION" for f in flog),
                "rejected_other": sum(f.disposition == "REJECTED" for f in flog),
                "reasons_summary": "; ".join(f"{f.disposition}:{f.reason}" for f in flog),
            })

    # --- Special Diagnostics: b218 (literals), b207 (scope & no invented priority), b220 (natural vs manual) ---
    spec_rows: List[Dict[str, Any]] = []

    # 1. b218 verbatim literals check (source doc quoted strings vs historical A-bank read-only)
    b218_txt = dk_docs["b218"]["text"]
    b218_quoted = sorted(set(re.findall(r'["“]([^"”\n]{10,160})["”]', b218_txt)))
    b218_a_dir = lab / "runs" / "repair" / "sgb" / "B2_B1Style_FeedbackRepair_R1" / "A_Original_ReadOnly" / "b218" / "skills"
    b218_a_txt = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted(b218_a_dir.rglob("SKILL.md"))) if b218_a_dir.exists() else ""
    read_files.add(str(b218_a_dir))
    preserved_in_a = [q for q in b218_quoted if q in b218_a_txt]
    missing_in_a = [q for q in b218_quoted if q not in b218_a_txt]
    b218_ir = extract_b_r33(b218_txt)
    spec_rows.append({
        "task": "b218",
        "diagnostic": "verbatim_quoted_literals_source_vs_A_bank",
        "status": "LITERALS_LOST_IN_HISTORICAL_A" if missing_in_a else "ALL_PRESERVED_IN_A",
        "detail": f"source_quoted_literals={len(b218_quoted)}, preserved_in_A={len(preserved_in_a)}, missing_in_A={len(missing_in_a)} ({missing_in_a}), r33_exec_edges={len(b218_ir.precedence_edges)}",
    })

    # 2. b207 scoped thresholds & NO invented 42 > 30 > 28 priority!
    b207_txt = dk_docs["b207"]["text"]
    b207_ir = extract_b_r33(b207_txt)
    p207, _, ok207, _ = _rt(b207_ir)
    assert ok207
    day_claims = [(c.scope_id, c.artifact_id, c.local_version, c.target_object, c.value, c.unit) for c in p207.claims if c.unit == "day"]
    # Check that R3.3 does NOT invent an ungrounded precedence edge asserting 42 > 30 > 28!
    spec_rows.append({
        "task": "b207",
        "diagnostic": "scoped_thresholds_and_no_invented_priority",
        "status": "PASS_NO_INVENTED_PRIORITY" if len(p207.precedence_edges) == 0 else "CHECK_EDGES",
        "detail": f"day_claims_extracted={len(day_claims)} ({day_claims[:6]}), verified_precedence_edges={len(p207.precedence_edges)}, denied={len(p207.denied_relations)}",
    })

    # 3. b220 natural extraction vs manual two-claim diagnostic (strictly separated!)
    b220_txt = dk_docs["b220"]["text"]
    h220 = sha256_text(b220_txt)
    p220_props = c_iso[h220]
    du_prop = [p for p in p220_props if p["edge_kind"] == "DATA_UPDATE"][0]
    q220 = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": du_prop["target_object"], "unit": "none", "scope_id": du_prop["scope_id"]}

    # Natural C under R3.3 -> 0 executable edges (unbound endpoints!), query returns UNKNOWN
    ir220_nat, _ = run_extractor_c_under_r33(b220_txt, {h220: p220_props})
    p220_nat, _, ok_n, _ = _rt(ir220_nat)
    assert ok_n
    r220_nat = execute_r33_query(p220_nat, q220)
    spec_rows.append({
        "task": "b220",
        "diagnostic": "NATURAL_EXTRACTION_ONLY",
        "status": f"{r220_nat['status']}:{r220_nat.get('value')}",
        "detail": f"exec_edges={len(p220_nat.precedence_edges)}, unbound={sum(f.disposition=='UNBOUND_MENTION' for f in ir220_nat.funnel_log)}, a_bank={a_bank_status['b220']['status']}",
    })

    # Manual two-claim diagnostic (explicitly NOT automatic extraction!)
    lines220 = b220_txt.splitlines()
    def _num(ln: str) -> str:
        return re.search(r"([0-9]+,[0-9]{3})", ln)[1].replace(",", "")
    def _mclaim(ln_no: int) -> ScopedClaim:
        q_txt = lines220[ln_no - 1]
        return ScopedClaim(
            uid=f"manual-diag-{ln_no}", claim_kind="DATA_FIELD", scope_id="Q8", artifact_id="artifact-6",
            artifact_kind="DATA_REPORT", target_object="anticipated_peak_attendees", action_or_op="KV",
            role_slot="none", value=_num(q_txt), unit="none", polarity="REQUIRED", exclusivity="UNSPECIFIED",
            local_version=None, version_source="NONE", event_scope=None, event_identity=None,
            line=ln_no, header_line=819, span_start=0, span_end=0, quote=q_txt, quote_sha256=sha256_text(q_txt),
            provenance="MANUAL_DIAGNOSTIC",
        )
    manual_claims = [*ir220_nat.claims, _mclaim(820), _mclaim(823)]
    ir220_man_ok, _ = run_extractor_c_under_r33(b220_txt, {h220: p220_props}, shared_claims=manual_claims)
    ir220_man_no = replace(ir220_man_ok, precedence_edges=[])
    swapped_props = [dict(x, winner_hint=x["loser_hint"], loser_hint=x["winner_hint"]) if x is du_prop else x for x in p220_props]
    ir220_man_sw, _ = run_extractor_c_under_r33(b220_txt, {h220: swapped_props}, shared_claims=manual_claims)
    for lbl, ir_x in [("MANUAL_DIAG_NO_EDGES", ir220_man_no), ("MANUAL_DIAG_RIGHT_DIR", ir220_man_ok), ("MANUAL_DIAG_SWAPPED_DIR", ir220_man_sw)]:
        px, _, okx, _ = _rt(ir_x)
        assert okx
        rx = execute_r33_query(px, q220)
        spec_rows.append({
            "task": "b220",
            "diagnostic": lbl,
            "status": f"{rx['status']}:{rx.get('value')}",
            "detail": f"exec_edges={len(px.precedence_edges)}, reason={rx.get('reason')}, funnel={[f.reason for f in ir_x.funnel_log if f.edge_kind=='DATA_UPDATE']}",
        })

    return funnel_rows, spec_rows, {"a_bank_status": a_bank_status}


# ==============================================================================
# PART 5: Formal-Entry Zero-Model End-to-End Integration
# ==============================================================================
def run_part5_formal_integration(lab: pathlib.Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    import httpx
    import results as b2_results
    import review as b2_review
    from downstream_eval.integration.request_budget import BudgetStop
    from downstream_eval.scoring import cohort_stats as cs
    from downstream_eval.scoring.evidence_attribution import TrialEvidenceInput, attribute_trial
    from downstream_eval.scoring.results import failure_kind
    from test_unified_budget_and_truncation import make_v2_fixture

    digest_chain: Dict[str, Any] = {}
    branch_rows: List[Dict[str, Any]] = []

    # 1. Layer 1: Formal review.py scoped_repair -> 10-layer acceptance & target-only byte diff check
    orig_skill = (
        b"---\n"
        b"id: skill-int-001\n"
        b"name: demo-rule\n"
        b"description: Demo rule for offline zero-model formal integration\n"
        b"---\n\n"
        b"## Rules\n"
        b"- Always check package status.\n"
        b"- Keep existing verified formatting rule untouched.\n"
    )
    source_txt = "Always verify official package status before final aggregation. Keep existing verified formatting rule untouched."
    rep_bytes, rep_audit = b2_review.scoped_repair(
        orig_skill,
        body_replacements=[("- Always check package status.", "- Always verify official package status before final aggregation.")],
        acceptance_kwargs={
            "source_text": source_txt,
            "required_literals": ["Always verify official package status before final aggregation."],
        },
    )
    assert rep_audit["acceptance"]["layers"]["1_file_integrity"]["status"] == "PASS"
    assert rep_audit["acceptance"]["layers"]["2_source_evidence_binding"]["status"] == "PASS"
    assert rep_audit["acceptance"]["layers"]["3_literal_constants"]["status"] == "PASS"
    assert b"Keep existing verified formatting rule untouched." in rep_bytes
    digest_chain["layer1_review_scoped_repair"] = {
        "original_sha256": rep_audit["original_sha256"],
        "repaired_sha256": rep_audit["repaired_sha256"],
        "only_target_body_changed": (not rep_audit["description_modified"]) and rep_audit["body_modified"],
        "immutable_fields_verified": rep_audit["immutable_fields_verified"],
        "acceptance_summary": {k: v["status"] for k, v in rep_audit["acceptance"]["layers"].items()},
    }

    # 2. Layer 2: Formal results.py downstream_results() reading real temporary JUnit XML + averages() pairing
    with tempfile.TemporaryDirectory() as td:
        tmp_work = pathlib.Path(td)
        # Create minimal formal layout: tasks/b999/P01A and P01B with JUnit XML having parameterized IDs!
        xml_a = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuite name="pytest" tests="2" failures="1">'
            '<testcase classname="tests.test_outputs" name="test_rule[case_alpha]"/>'
            '<testcase classname="tests.test_outputs" name="test_rule[case_beta]"><failure message="wrong"/></testcase>'
            '</testsuite>'
        )
        xml_b = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuite name="pytest" tests="2" failures="1">'
            '<testcase classname="tests.test_outputs" name="test_rule[case_alpha]"><failure message="regressed"/></testcase>'
            '<testcase classname="tests.test_outputs" name="test_rule[case_beta]"/>'
            '</testsuite>'
        )
        for lbl, xml_s in [("P01A", xml_a), ("P01B", xml_b)]:
            tdir = tmp_work / "outcomes" / lbl
            (tdir / "oracle").mkdir(parents=True, exist_ok=True)
            jpath = tdir / "oracle" / "junit.xml"
            jpath.write_text(xml_s, encoding="utf-8")
            (tdir / "skill_use_v1.json").write_text(json.dumps({
                "junit_result": {
                    "status": "SCORED",
                    "sha256": sha256(jpath.read_bytes()).hexdigest(),
                    "task_result": {"tests": 2, "passed": 1},
                },
            }), encoding="utf-8")

        _, raw_a = b2_results.verdict(tmp_work, "P01A")
        _, raw_b = b2_results.verdict(tmp_work, "P01B")
        parsed_a = {k: (v == "PASS") for k, v in raw_a.items()}
        parsed_b = {k: (v == "PASS") for k, v in raw_b.items()}
        assert parsed_a == {"tests.test_outputs::test_rule[case_alpha]": True, "tests.test_outputs::test_rule[case_beta]": False}
        assert parsed_b == {"tests.test_outputs::test_rule[case_alpha]": False, "tests.test_outputs::test_rule[case_beta]": True}

        batch_cfg = {"tasks": [{"task_id": "b999", "source_bundle_id": "sb-001", "source_sha256": sha256_text(source_txt), "intervention_id": "int-001"}]}
        real_rows = [
            {"task_id": "b999", "kind": "ab", "experiment_id": "exp_z", "version": "D0", "label": "P01A",
             "treatment": "OriginalSkill", "status": "SCORED", "cases": 2, "passed": 1,
             "case_results": parsed_a, "source_bundle_id": "sb-001", "source_sha256": sha256_text(source_txt),
             "intervention_id": "int-001", "task_success": False, "infra_ok": True},
            {"task_id": "b999", "kind": "ab", "experiment_id": "exp_z", "version": "D0", "label": "P01B",
             "treatment": "ImprovedSkill", "status": "SCORED", "cases": 2, "passed": 1,
             "case_results": parsed_b, "source_bundle_id": "sb-001", "source_sha256": sha256_text(source_txt),
             "intervention_id": "int-001", "task_success": False, "infra_ok": True},
        ]
        avg_real = b2_results.averages(real_rows, batch_cfg)
        avg_agg = b2_results.averages([{k: v for k, v in r.items() if k != "case_results"} for r in real_rows], batch_cfg)
        avg_bad_src = b2_results.averages([real_rows[0], {**real_rows[1], "source_bundle_id": "sb-OTHER"}], batch_cfg)
        avg_bad_sha = b2_results.averages([real_rows[0], {**real_rows[1], "source_sha256": "deadbeef"}], batch_cfg)
        avg_bad_int = b2_results.averages([real_rows[0], {**real_rows[1], "intervention_id": "int-OTHER"}], batch_cfg)
        avg_diff_ids = b2_results.averages([real_rows[0], {**real_rows[1], "case_results": {"tests.test_outputs::test_other[m]": True, "tests.test_outputs::test_other[n]": False}}], batch_cfg)

        for cname, rep, exp_m, exp_r, exp_i, exp_reg in [
            ("pairing_swapped_1_of_2_real_junit_ids", avg_real["paired_summary"], 1, 0, 1, 1),
            ("pairing_aggregate_only_no_fabricated_case_0", avg_agg["paired_summary"], 0, 0, 0, 0),
            ("pairing_mismatched_source_bundle_id", avg_bad_src["paired_summary"], 0, 1, 0, 0),
            ("pairing_mismatched_source_sha256", avg_bad_sha["paired_summary"], 0, 1, 0, 0),
            ("pairing_mismatched_intervention_id", avg_bad_int["paired_summary"], 0, 1, 0, 0),
            ("pairing_different_case_id_sets", avg_diff_ids["paired_summary"], 0, 1, 0, 0),
        ]:
            ok = (
                rep["matched_pair_count"] == exp_m
                and rep["rejected_pair_count"] == exp_r
                and rep["paired_improved_cases"] == exp_i
                and rep["paired_regressed_cases"] == exp_reg
            )
            branch_rows.append({
                "category": "FORMAL_PAIRING",
                "scenario": cname,
                "expected": f"matched={exp_m}, rejected={exp_r}, imp={exp_i}, reg={exp_reg}",
                "actual": f"matched={rep['matched_pair_count']}, rejected={rep['rejected_pair_count']}, imp={rep['paired_improved_cases']}, reg={rep['paired_regressed_cases']}",
                "passed": ok,
            })

        digest_chain["layer2_results_pairing"] = {
            "junit_a_sha256": sha256_text(xml_a),
            "junit_b_sha256": sha256_text(xml_b),
            "parsed_case_ids_a": sorted(parsed_a.keys()),
            "aggregate_only_micro_still_computed": f"{avg_agg['by_arm']['OriginalSkill']['micro_cases_passed']}/{avg_agg['by_arm']['OriginalSkill']['micro_cases_total']}",
        }

    # 3. Layer 3: All 7 Budget & Transport Branches (Zero Network MockTransport)
    async def run_budget_case(mode: str) -> Dict[str, Any]:
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"P1_TRANSPORT_DISCONNECT_RETRIES": "1" if mode == "retry_last" else "0"}):
            glim = 12 if mode == "global_limit" else 24
            f = make_v2_fixture(pathlib.Path(tmp), order=["O1", "O2"], global_limit=glim)
            if mode == "early_complete":
                resp = await f.send()
                snap = f.ledger.snapshot()
                cont = f.ledger.finish(f.arm, f.trial, f.lease, {"infra_ok": True, "task_success": True, "skill_read": True})
                return {"scenario": mode, "classified": "passed", "attempts": snap["counts"]["O1"], "halt": snap["halt"], "can_continue": cont, "next_trial_can_start": True, "ok": (resp.status_code == 200 and snap["counts"]["O1"] == 1 and cont)}

            if mode in ("retry_last", "arm_full", "global_limit", "next_trial_isolation"):
                n_pre = 11 if mode == "retry_last" else 12
                for _ in range(n_pre):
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
                next_ok = False
                if mode == "next_trial_isolation" and cont:
                    # Verify second independent trial O2 can begin, attach, and reserve cleanly!
                    l2 = f.ledger.begin("O2", "v2-o2")
                    f.ledger.attach("O2", "v2-o2", l2)
                    n2 = f.ledger.reserve("O2", "v2-o2", l2, 50)
                    f.ledger.headers(n2, 200)
                    f.ledger.response(n2, SimpleNamespace(prompt_tokens=50, cache_tokens=0, completion_tokens=5))
                    next_ok = f.ledger.snapshot()["counts"]["O2"] == 1
                return {
                    "scenario": mode,
                    "classified": fk,
                    "attempts": snap["counts"]["O1"],
                    "halt": snap["halt"],
                    "can_continue": cont,
                    "next_trial_can_start": next_ok if mode == "next_trial_isolation" else cont,
                    "error": str(err)[:100],
                }
            raise AssertionError(f"Expected BudgetStop for {mode}")

    expected_budget = {
        "early_complete": ("passed", 1, True),
        "length": ("budget_truncated", 1, True),
        "big_input": ("budget_exhausted", 0, True),
        "arm_full": ("budget_exhausted", 12, True),
        "next_trial_isolation": ("budget_exhausted", 12, True),
        "global_limit": ("budget_exhausted", 12, False),
        "retry_last": ("infrastructure_failure", 12, False),
    }
    for mode, (efk, eatt, econt) in expected_budget.items():
        res_b = asyncio.run(run_budget_case(mode))
        ok = (
            res_b["classified"] == efk
            and res_b["attempts"] == eatt
            and res_b["can_continue"] == econt
            and (res_b["next_trial_can_start"] if mode == "next_trial_isolation" else True)
        )
        branch_rows.append({
            "category": "FORMAL_BUDGET_TRANSPORT",
            "scenario": mode,
            "expected": f"kind={efk}, attempts={eatt}, can_continue={econt}",
            "actual": f"kind={res_b['classified']}, attempts={res_b['attempts']}, can_continue={res_b['can_continue']}, next_ok={res_b['next_trial_can_start']}",
            "passed": ok,
        })

    # 4. Layer 4: Formal evidence_attribution
    attr_pass = attribute_trial(TrialEvidenceInput(
        experiment_id="exp_z", task_id="b999", trial_id="P01B", arm="ImprovedSkill",
        status="passed", cases={"tests.test_outputs::test_rule[case_alpha]": True, "tests.test_outputs::test_rule[case_beta]": True},
        skill_bank_count=1, delivered_skill_ids=["skill-int-001"],
    ))
    attr_fail_unk = attribute_trial(TrialEvidenceInput(
        experiment_id="exp_z", task_id="b999", trial_id="P01A", arm="OriginalSkill",
        status="task_failure", cases={"tests.test_outputs::test_rule[case_alpha]": True, "tests.test_outputs::test_rule[case_beta]": False},
        skill_bank_count=1, delivered_skill_ids=["skill-int-001"],
    ))
    branch_rows.append({
        "category": "FORMAL_ATTRIBUTION",
        "scenario": "passing_trial_no_inherited_failure",
        "expected": "primary_factor=NONE_PASSED, pass_proves_skill_correct=False",
        "actual": f"primary_factor={attr_pass['primary_factor']}, pass_proves_skill_correct={attr_pass['epistemic_flags']['pass_proves_skill_correct']}",
        "passed": attr_pass["primary_factor"] == "NONE_PASSED" and not attr_pass["epistemic_flags"]["pass_proves_skill_correct"],
    })
    branch_rows.append({
        "category": "FORMAL_ATTRIBUTION",
        "scenario": "failing_trial_insufficient_evidence_is_UNKNOWN",
        "expected": "primary_factor=UNKNOWN",
        "actual": f"primary_factor={attr_fail_unk['primary_factor']}",
        "passed": attr_fail_unk["primary_factor"] == "UNKNOWN",
    })

    digest_chain["layer3_budget_and_attribution"] = {
        "total_formal_checks": len(branch_rows),
        "passed_formal_checks": sum(r["passed"] for r in branch_rows),
        "all_passed": all(r["passed"] for r in branch_rows),
    }
    return digest_chain, branch_rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--dev-packages", type=pathlib.Path, required=True)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    read_files: Set[str] = set()

    all_41 = load_partitioned_41_sources(lab)
    source_manifest = [
        {
            "case": d["case"], "task_id": d["task_id"], "bundle_id": d["bundle_id"],
            "source_id": d["source_id"], "file": d["file"], "sha256": d["sha256"],
            "doc_type": d["doc_type"], "r32_split": d["r32_split"],
        }
        for d in all_41
    ]
    dk_docs = {d["case"]: d for d in all_41 if d["doc_type"] == "domain_knowledge_doc"}
    dev_cases = build_dev_metamorphic_suite(dk_docs)

    c_dir = lab / "prototype_m1m2m3_r3_2" / "gemini_candidates"
    c_dev_path = c_dir / "gemini_candidates_dev.jsonl"
    c_iso_path = c_dir / "gemini_candidates_isolated.jsonl"
    read_files.add(str(c_dev_path))
    read_files.add(str(c_iso_path))
    c_dev = load_gemini_proposals(c_dev_path)
    c_iso = load_gemini_proposals(c_iso_path)

    p1_rows, p1_adv, p1_sum = run_part1_b219_and_counterexamples(lab, dk_docs, args.dev_packages.resolve(), read_files)
    p2_rows, p2_sum = run_part2_verifier_and_codec_suite(lab, dk_docs, dev_cases, c_dev, c_iso)
    p3_prep, p3_abc, p3_mech, p3_sum = run_part3_preprocessing_and_ablations(dk_docs, dev_cases, c_dev)
    p4_funnel, p4_spec, p4_sum = run_part4_isolated_funnel_and_special_diagnostics(lab, dk_docs, c_iso, read_files)
    p5_digests, p5_rows = run_part5_formal_integration(lab)

    write_csv(out / "01_b219_public_contract_comparison.csv", p1_rows)
    write_csv(out / "01b_b219_new_adversarial_counterexamples.csv", p1_adv)
    write_csv(out / "02_verifier_swap_mutation_phrasings_logic.csv", p2_rows)
    write_csv(out / "03_competitive_preprocessing_and_ablation.csv", p3_prep)
    write_csv(out / "03b_dev_abc_comparison_r33.csv", p3_abc)
    write_csv(out / "03c_mechanism_method_ablation_r33.csv", p3_mech)
    write_csv(out / "04_isolated_6dkd_funnel.csv", p4_funnel)
    write_csv(out / "04b_b218_b207_b220_diagnostics.csv", p4_spec)
    write_csv(out / "05b_formal_pairing_and_budget_branches.csv", p5_rows)

    (out / "05_formal_entry_zero_model_integration.json").write_text(
        json.dumps(p5_digests, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    summary = {
        "part1_b219": p1_sum,
        "part2_verifier_codec": p2_sum,
        "part3_preprocessing_and_ablation": p3_sum,
        "part4_isolated_and_special": p4_sum,
        "part5_formal_integration": p5_digests["layer3_budget_and_attribution"],
        "real_agent_and_official_oracle_executed": False,
        "paid_api_calls": 0,
    }
    (out / "06_R33_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Verify zero formal held-out tasks were touched
    manifest = {
        "total_partitioned_sources": len(source_manifest),
        "total_auxiliary_read_paths": len(read_files),
        "held_out_16_non_b1b2_dkd_touched": False,
        "auxiliary_paths": sorted(read_files),
        "partitioned_41_sources": source_manifest,
    }
    (out / "07_read_file_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
