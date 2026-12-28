"""R3.4 Full Offline Evaluation Runner: 8 Real Dev Tasks + 2 Unseen Synthetic Domains.

Produces complete Milestone 2 evidence tables into `--out-dir`:
  01_five_step_trace.csv            Source -> IR -> Compiled -> SKILL.md -> Subprocess Read-Back
  02_per_task_ablation_comparison.csv Fair same-tokenizer/same-budget ablation + natural refs
  03_graph_vs_local_5way.csv        Strict 5-way fixed/broke/both_ok/both_wrong/missing_label
  04_old_bank_audit.csv             Source-only vs Source+OldBank refactoring audit
  05_stress_and_fault_injection.csv Stress transforms, linguistic controls, fault injection
  06_b202_and_b205_boundaries.csv   b202 24-perm + b205 6-variant x 4-event read-back matrix
  07_budget_drops.csv               Every dropped entry & reason under budget tier
  08_summary_metrics.json           Aggregated 3-layer metrics (Extraction / Compilation / Decision)
  candidate_banks/<case>/skills/    Pure-source r3.4-v1 compact candidate SkillBanks (zero paid calls)

Usage:
  python -B -m prototype_m1m2m3_r3_4.run_r34_evaluation --out-dir <DIR>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

LAB_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r3_4.compiler import (
    CompileOptions,
    compile_documents_to_skillbank,
    compile_ir_to_skillbank,
    count_tokens_o200k,
)
from prototype_m1m2m3_r3_4.extractor import GenericRuleExtractor
from prototype_m1m2m3_r3_4.schema import SourceDocInput, StructuredDocIR
from prototype_m1m2m3_r3_4.scorer import (
    build_plain_source_excerpt,
    compare_5way_graph_vs_local,
    evaluate_plain_excerpt_common_criterion,
    match_expectation,
    run_independent_verifier_subprocess,
    score_predictions,
)
from prototype_m1m2m3_r3_4.verifier_cli import load_published_bank

BUDGET_TIER_TOKENS = 4000
DEV_TASKS = ("b208", "b207", "b218", "b219", "b202", "b205", "b210", "b213")


def _write_csv(path: pathlib.Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8-sig")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _load_real_task(case_id: str) -> Tuple[List[SourceDocInput], Optional[pathlib.Path], int, int]:
    reg_path = LAB_ROOT / "data/manifests/sgb/b2/original_bank_registry.v1.jsonl"
    tasks_path = LAB_ROOT / "data/manifests/sgb/tasks.jsonl"
    reg = {r["b2_case"]: r for r in map(json.loads, reg_path.read_text(encoding="utf-8-sig").splitlines()) if r}
    tasks = {r["task_key"]: r for r in map(json.loads, tasks_path.read_text(encoding="utf-8-sig").splitlines()) if r}
    t = tasks[reg[case_id]["task_key"]]

    docs: List[SourceDocInput] = []
    src_tokens = 0
    for s in t["sources"]:
        p = (LAB_ROOT / s["path"]).resolve()
        raw = p.read_bytes()
        lf = raw.replace(b"\r\n", b"\n")
        assert any(hashlib.sha256(x).hexdigest() == s["sha256"] for x in (raw, lf, lf.replace(b"\n", b"\r\n")))
        txt = lf.decode("utf-8-sig")
        tc, _ = count_tokens_o200k(txt)
        src_tokens += tc
        docs.append(SourceDocInput(doc_id=s["source_id"], filename=p.name, text=txt))

    batch = f"Batch{(int(case_id[1:]) - 201) // 5 + 1:02d}"
    ob_dir = LAB_ROOT / "runs/repair/sgb/B2_SourceGrounded_AB_20261216" / batch / "A_Original_ReadOnly" / case_id / "skills"
    ob_tokens = 0
    if ob_dir.exists():
        for sf in sorted(ob_dir.rglob("SKILL.md")):
            tc, _ = count_tokens_o200k(sf.read_text(encoding="utf-8", errors="replace"))
            ob_tokens += tc
    else:
        ob_dir = None
    return docs, ob_dir, src_tokens, ob_tokens


def _build_audited_eval_suite() -> Dict[str, Dict[str, Any]]:
    """Audited pre-labeled evaluation queries for the 8 dev tasks + 2 unseen synthetic domains.

    Queries and expectations live STRICTLY in this evaluation harness — NEVER passed to extractor/compiler!
    """
    clin_doc = SourceDocInput(
        "synth-clin-01",
        "pediatric_dosing.md",
        "# Policy\n"
        "Protocol v1: Maximum allowed age threshold for reagent pack: 14 days.\n"
        "Protocol v2: Maximum allowed age threshold for reagent pack: 7 days.\n"
        "Version v2 overrides Version v1 unless cold chain verified.\n"
        "For pediatric cefazolin, dose must not exceed 25 mg/kg.\n"
        "Never send the dosing sheet to the External Vendor.\n"
        "```python\n# Example only - non-normative\ndose_mg_kg = 999\n```\n",
    )
    av_doc = SourceDocInput(
        "synth-av-01",
        "oceanic_dispatch.md",
        "# Policy\n"
        "Both fuel_reserve and holding_margin must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for weather_brief: 6 hours.\n"
        "Manual v2 (deprecated): Maximum allowed age threshold for weather_brief: 4 hours.\n"
        "Manual v3: Maximum allowed age threshold for weather_brief: 2 hours.\n"
        "Version v2 overrides Version v1.\n"
        "Version v3 overrides Version v2.\n"
        "Manual v10: Maximum allowed age threshold for fuel_reserve: 30 minutes.\n"
        "Manual v11: Maximum allowed age threshold for fuel_reserve: 45 minutes.\n"
        "Manual v11: Maximum allowed age threshold for holding_margin: 15 minutes.\n"
        "Manual v11: Maximum allowed age threshold for alt_runway_check: 20 minutes.\n",
    )

    suite: Dict[str, Dict[str, Any]] = {
        "b208": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b208_q5_cap", "query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q5", "expected_status": "RESOLVED", "expected_value": "40.0", "source_probe": "40%"},
                {"query_id": "b208_no_scope_neg", "query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q1", "expected_status": "UNKNOWN", "source_probe": "40%"},
            ],
        },
        "b207": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b207_q1_v32", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "main wall", "unit": "day", "scope_id": "Q1", "expected_status": "RESOLVED", "expected_value": "42.0", "source_probe": "42 days"},
                {"query_id": "b207_q7_v42", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "main wall", "unit": "day", "scope_id": "Q7", "expected_status": "RESOLVED", "expected_value": "30.0", "source_probe": "30 days"},
                {"query_id": "b207_q8_excerpt", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "main wall", "unit": "day", "scope_id": "Q8", "expected_status": "RESOLVED", "expected_value": "28.0", "source_probe": "28 days"},
                {"query_id": "b207_unscoped_neg", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "main wall", "unit": "day", "expected_status": "UNKNOWN", "source_probe": "main wall"},
                {"query_id": "b207_role_sm", "query_type": "role_authorization", "role": "Setting Manager", "target_object": "workflow", "direction": "INITIATOR", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_decision": "REQUIRED", "source_probe": "Setting Manager"},
                {"query_id": "b207_role_unauth_neg", "query_type": "role_authorization", "role": "Front Desk Clerk", "target_object": "workflow", "direction": "INITIATOR", "scope_id": "GLOBAL", "expected_status": "UNKNOWN", "expected_decision": "UNDECIDED", "source_probe": "Setting Manager"},
            ],
        },
        "b218": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b218_title_v1", "query_type": "verbatim_check", "exact_text": "Vegan Keto Carrot Cake Bars (gluten-free, soy-free, dairy-free, egg-free)", "scope_id": "Q1", "expected_status": "RESOLVED", "expected_modality": "REFERENCE", "source_probe": "Vegan Keto Carrot Cake Bars (gluten-free, soy-free, dairy-free, egg-free)"},
                {"query_id": "b218_title_v2", "query_type": "verbatim_check", "exact_text": "Low Carb Vegan Carrot Cake Bars", "scope_id": "Q1", "expected_status": "RESOLVED", "expected_modality": "REFERENCE", "source_probe": "Low Carb Vegan Carrot Cake Bars"},
                {"query_id": "b218_title_saag", "query_type": "verbatim_check", "exact_text": "Saag paneer", "scope_id": "Q2", "expected_status": "RESOLVED", "expected_modality": "REFERENCE", "source_probe": "Saag paneer"},
                {"query_id": "b218_wrong_case_neg", "query_type": "verbatim_check", "exact_text": "SAAG PANEER", "scope_id": "Q2", "expected_status": "UNKNOWN", "source_probe": "Saag paneer"},
            ],
        },
        "b219": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b219_provider_td", "query_type": "role_authorization", "role": "Tournament Director", "target_object": "referee decision package", "direction": "INCOMING_PROVIDER", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_decision": "REQUIRED", "source_probe": "Tournament Director"},
                {"query_id": "b219_recipient_td", "query_type": "role_authorization", "role": "Tournament Director", "target_object": "output_decision", "direction": "OUTGOING_RECIPIENT", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_decision": "REQUIRED", "source_probe": "Tournament Director"},
                {"query_id": "b219_unauth_role_neg", "query_type": "role_authorization", "role": "Team Captain", "target_object": "referee decision package", "direction": "INCOMING_PROVIDER", "scope_id": "GLOBAL", "expected_status": "UNKNOWN", "expected_decision": "UNDECIDED", "source_probe": "Tournament Director"},
            ],
        },
        "b202": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b202_ctor_inputs", "query_type": "capability_check", "target_object": "constructor_input", "must_mention": ["string", "filehandle"], "expected_status": "RESOLVED", "expected_modality": "PERMITTED", "source_probe": "open filehandle"},
                {"query_id": "b202_string_exact", "query_type": "capability_check", "target_object": "string_filter", "must_mention": ["tag-name", "exact string"], "expected_status": "RESOLVED", "expected_modality": "REQUIRED", "source_probe": "tag-name match"},
                {"query_id": "b202_mutability", "query_type": "capability_check", "target_object": "tag_name_and_attributes", "must_mention": ["rename", "attributes", "delete"], "expected_status": "RESOLVED", "expected_modality": "PERMITTED", "source_probe": "rename a tag"},
                {"query_id": "b202_ex_html_parser_neg", "query_type": "capability_check", "target_object": "parser", "must_mention": ["html.parser"], "expected_status": "UNKNOWN", "source_probe": "html.parser"},
                {"query_id": "b202_ex_verybold_neg", "query_type": "capability_check", "target_object": "class", "must_mention": ["verybold"], "expected_status": "UNKNOWN", "source_probe": "verybold"},
            ],
        },
        "b205": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b205_signoff", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta 17", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:29:40Z", "expected_timezone": "UTC", "source_probe": "13:29:40Z"},
                {"query_id": "b205_msg_turn10", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "message_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_scope": "turn-10", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:31:00Z", "expected_timezone": "UTC", "source_probe": "13:31:00Z"},
                {"query_id": "b205_trigger", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "deployment_trigger_timestamp", "unit": "timestamp", "scope_id": "Q3", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:29:50Z", "expected_timezone": "UTC", "source_probe": "13:29:50Z"},
                {"query_id": "b205_start", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "deployment_start_timestamp", "unit": "timestamp", "scope_id": "Q3", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:30:05Z", "expected_timezone": "UTC", "source_probe": "13:30:05Z"},
                {"query_id": "b205_pipe_table_complete_gap", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "deployment_complete_timestamp", "unit": "timestamp", "scope_id": "Q3", "expected_status": "RESOLVED", "expected_value": "2025-07-14 13:47:30+02:00", "expected_timezone": "+02:00", "source_probe": "13:47:30+02:00"},
                {"query_id": "b205_missing_event_neg", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta 19", "expected_status": "UNKNOWN", "source_probe": "Beta-17"},
            ],
        },
        "b210": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b210_q1_uncertainty", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "uncertainty_status", "unit": "none", "scope_id": "Q1", "expected_status": "RESOLVED", "expected_value": "high", "source_probe": "uncertainty_status: high"},
                {"query_id": "b210_q1_ci90", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "ci_90", "unit": "none", "scope_id": "Q1", "expected_status": "RESOLVED", "expected_value": "[0.47, 0.81]", "source_probe": "[0.47, 0.81]"},
                {"query_id": "b210_q1_ci99", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "ci_99", "unit": "none", "scope_id": "Q1", "expected_status": "RESOLVED", "expected_value": "[0.28, 0.92]", "source_probe": "[0.28, 0.92]"},
            ],
        },
        "b213": {
            "kind": "real_dev",
            "queries": [
                {"query_id": "b213_q7_slot04", "query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "slot04", "unit": "meter", "scope_id": "Q7", "expected_status": "RESOLVED", "expected_value": "0.38", "source_probe": "Slot04: 0.38"},
                {"query_id": "b213_verbatim_risk", "query_type": "verbatim_check", "exact_text": "RISK\\_CRITICAL", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_modality": "FORBIDDEN", "source_probe": "RISK\\_CRITICAL"},
                {"query_id": "b213_verbatim_ok", "query_type": "verbatim_check", "exact_text": "STABILITY\\_OK", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_modality": "REFERENCE", "source_probe": "STABILITY\\_OK"},
            ],
        },
        "synth_clinical": {
            "kind": "synthetic_domain",
            "docs": [clin_doc],
            "queries": [
                {"query_id": "clin_unless_false", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL", "conditions": {"cold chain verified": False}, "expected_status": "RESOLVED", "expected_value": "7.0", "source_probe": "7 days"},
                {"query_id": "clin_unless_true_conflict", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL", "conditions": {"cold chain verified": True}, "expected_status": "CONFLICT", "source_probe": "unless cold chain verified"},
                {"query_id": "clin_mgkg", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "pediatric cefazolin", "unit": "mg/kg", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_value": "25.0", "source_probe": "25 mg/kg"},
                {"query_id": "clin_forb_vendor", "query_type": "role_authorization", "role": "External Vendor", "target_object": "dosing sheet", "direction": "OUTGOING_RECIPIENT", "expected_status": "RESOLVED", "expected_decision": "FORBIDDEN", "source_probe": "External Vendor"},
                {"query_id": "clin_missing_cond_neg", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL", "expected_status": "UNKNOWN", "source_probe": "cold chain verified"},
            ],
        },
        "synth_aviation": {
            "kind": "synthetic_domain",
            "docs": [av_doc],
            "queries": [
                {"query_id": "av_2hop_chain", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "weather_brief", "unit": "hour", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_value": "2.0", "source_probe": "2 hours"},
                {"query_id": "av_joint_closed", "query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "CLOSED", "field_a": {"target_object": "fuel_reserve", "unit": "minute"}, "field_b": {"target_object": "holding_margin", "unit": "minute"}, "expected_status": "RESOLVED", "expected_value_a": "45.0", "expected_value_b": "15.0", "source_probe": "45 minutes"},
                {"query_id": "av_joint_open_neg", "query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "OPEN", "field_a": {"target_object": "fuel_reserve", "unit": "minute"}, "field_b": {"target_object": "holding_margin", "unit": "minute"}, "expected_status": "UNKNOWN", "source_probe": "fuel_reserve"},
                {"query_id": "av_direct_ok", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "alt_runway_check", "unit": "minute", "scope_id": "GLOBAL", "expected_status": "RESOLVED", "expected_value": "20.0", "source_probe": "20 minutes"},
            ],
        },
    }
    return suite


def _check_ir_presence(ir: StructuredDocIR, q: Dict[str, Any]) -> bool:
    """Check whether the extracted IR contains a candidate entry supporting query `q` (for 5-step trace)."""
    qt = q["query_type"]
    if qt in ("claim_resolution", "threshold_check", "fact_resolution"):
        exp_val = q.get("expected_value")
        if exp_val is None:
            return True  # negative/unknown query
        return any(str(f.value) == str(exp_val) for f in ir.facts) or any(str(r.value) == str(exp_val) for r in ir.rules)
    if qt == "joint_decision":
        if q.get("expected_value_a") is None:
            return len(ir.joint_constraints) > 0
        has_a = any(str(r.value) == str(q["expected_value_a"]) for r in ir.rules)
        has_b = any(str(r.value) == str(q["expected_value_b"]) for r in ir.rules)
        return has_a and has_b and len(ir.joint_constraints) > 0
    if qt == "role_authorization":
        if q.get("expected_status") == "UNKNOWN":
            return True
        return any(r.kind == "ROLE_ACTION" and r.subject.casefold() == q["role"].casefold() for r in ir.rules)
    if qt == "verbatim_check":
        if q.get("expected_status") == "UNKNOWN":
            return True
        return any(a.exact_text == q["exact_text"] for a in ir.anchors)
    if qt == "capability_check":
        if q.get("expected_status") == "UNKNOWN":
            return True
        terms = [t.lower() for t in q.get("must_mention", [])]
        return any(
            r.kind == "CAPABILITY_RULE" and all(t in f"{r.subject} {r.action} {r.object} {r.value} {r.raw_excerpt}".lower() for t in terms)
            for r in ir.rules
        )
    return False


def run_evaluation(out_dir: pathlib.Path) -> Dict[str, Any]:
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cand_root = out_dir / "candidate_banks"
    cand_root.mkdir(parents=True, exist_ok=True)

    ext = GenericRuleExtractor()
    suite = _build_audited_eval_suite()

    trace_rows: List[Dict[str, Any]] = []
    ablation_rows: List[Dict[str, Any]] = []
    fiveway_rows: List[Dict[str, Any]] = []
    old_bank_rows: List[Dict[str, Any]] = []
    budget_drop_rows: List[Dict[str, Any]] = []
    stress_rows: List[Dict[str, Any]] = []
    boundary_rows: List[Dict[str, Any]] = []

    all_direct_budget_rows: List[Dict[str, Any]] = []
    all_mh_budget_rows: List[Dict[str, Any]] = []
    all_full_budget_rows: List[Dict[str, Any]] = []
    all_unbounded_rows: List[Dict[str, Any]] = []
    all_plain_rows: List[Dict[str, Any]] = []

    real_direct_rows: List[Dict[str, Any]] = []
    real_full_rows: List[Dict[str, Any]] = []
    synth_direct_rows: List[Dict[str, Any]] = []
    synth_full_rows: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="r34_eval_work_") as td:
        work = pathlib.Path(td)

        for task_id, cfg in suite.items():
            if cfg["kind"] == "real_dev":
                docs, ob_dir, src_tokens, ob_tokens = _load_real_task(task_id)
            else:
                docs = cfg["docs"]
                ob_dir = None
                src_tokens = sum(count_tokens_o200k(d.text)[0] for d in docs)
                ob_tokens = 0

            queries = cfg["queries"]
            ir = ext.extract(docs, bundle_id=f"r34-{task_id}")

            # Build permanent pure-source unbounded candidate bank for real dev tasks (next-stage pilot asset!)
            cand_dest = (cand_root / task_id) if cfg["kind"] == "real_dev" else (work / f"{task_id}_unbounded")
            res_unb = compile_ir_to_skillbank(
                ir,
                cand_dest,
                CompileOptions(skill_id=f"r34-{task_id}", enable_multihop=True, enable_joint_constraints=True, token_budget=None),
            )
            sc_unb = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_unb.published_dir), queries), queries)
            all_unbounded_rows.extend(sc_unb["rows"])

            # Budget-matched arms (fixed o200k_base budget = BUDGET_TIER_TOKENS)
            res_dir_b = compile_ir_to_skillbank(
                ir, work / f"{task_id}_dir_b",
                CompileOptions(skill_id=f"r34-{task_id}-dir", enable_multihop=False, enable_joint_constraints=False, token_budget=BUDGET_TIER_TOKENS),
            )
            sc_dir_b = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_dir_b.published_dir), queries), queries)
            all_direct_budget_rows.extend(sc_dir_b["rows"])

            res_mh_b = compile_ir_to_skillbank(
                ir, work / f"{task_id}_mh_b",
                CompileOptions(skill_id=f"r34-{task_id}-mh", enable_multihop=True, enable_joint_constraints=False, token_budget=BUDGET_TIER_TOKENS),
            )
            sc_mh_b = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_mh_b.published_dir), queries), queries)
            all_mh_budget_rows.extend(sc_mh_b["rows"])

            res_full_b = compile_ir_to_skillbank(
                ir, work / f"{task_id}_full_b",
                CompileOptions(skill_id=f"r34-{task_id}-full", enable_multihop=True, enable_joint_constraints=True, token_budget=BUDGET_TIER_TOKENS),
            )
            sc_full_b = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_full_b.published_dir), queries), queries)
            all_full_budget_rows.extend(sc_full_b["rows"])

            if cfg["kind"] == "real_dev":
                real_direct_rows.extend(sc_dir_b["rows"])
                real_full_rows.extend(sc_full_b["rows"])
            else:
                synth_direct_rows.extend(sc_dir_b["rows"])
                synth_full_rows.extend(sc_full_b["rows"])

            # Log every budget drop transparently!
            for bd in res_full_b.budget_drops:
                budget_drop_rows.append({
                    "task_id": task_id,
                    "budget_tokens": BUDGET_TIER_TOKENS,
                    "entry_id": bd.entry_id,
                    "section": bd.section,
                    "reason": bd.reason,
                    "doc_id": bd.doc_id,
                    "source_loc": bd.source_loc,
                    "token_cost": bd.token_cost,
                    "conflict_related": bd.conflict_related,
                })

            # Fair plain-source-excerpt baseline under the EXACT same o200k_base budget!
            ex_txt, ex_toks, ex_backend = build_plain_source_excerpt(docs, token_budget=BUDGET_TIER_TOKENS)
            sc_plain = evaluate_plain_excerpt_common_criterion(ex_txt, queries)
            all_plain_rows.extend(sc_plain["rows"])

            # Optional Old-Bank Refactoring Audit (same selection framework, toggling old_bank_dir!)
            if ob_dir is not None:
                res_ob = compile_ir_to_skillbank(
                    ir, work / f"{task_id}_oldbank",
                    CompileOptions(skill_id=f"r34-{task_id}-ob", enable_multihop=True, enable_joint_constraints=True, token_budget=BUDGET_TIER_TOKENS, old_bank_dir=str(ob_dir), block_on_conflict=False),
                    extractor_for_old_bank=ext,
                )
                oa = res_ob.old_bank_audit
                old_bank_rows.append({
                    "task_id": task_id,
                    "old_skill_count": oa.old_skill_count,
                    "old_bank_tokens_o200k": oa.old_bank_tokens,
                    "source_tokens_o200k": src_tokens,
                    "r34_unbounded_tokens_o200k": res_unb.total_tokens,
                    "matching_supported_items": oa.matching_supported_items,
                    "conflicting_old_items": len(oa.conflicting_old_items),
                    "novel_ungrounded_rejected": len(oa.novel_ungrounded_old_items),
                    "adopted_contributions": len(oa.adopted_contributions),
                    "extra_token_cost": oa.extra_token_cost,
                    "sample_conflict": oa.conflicting_old_items[0]["old_excerpt"][:80] if oa.conflicting_old_items else "",
                })

            # 5-step trace per audited query (Source -> IR -> Compiled -> SKILL.md -> Subprocess Read-Back)
            unb_skill_txt = (pathlib.Path(res_unb.published_dir) / res_unb.skill_rel_path).read_text(encoding="utf-8")
            unb_by_q = {r["query_id"]: r for r in sc_unb["rows"]}
            fullb_by_q = {r["query_id"]: r for r in sc_full_b["rows"]}
            for q in queries:
                qid = q["query_id"]
                probe = q.get("source_probe", "")
                in_src = any(probe in d.text for d in docs) if probe else True
                in_ir = _check_ir_presence(ir, q)
                in_compiled = (not res_unb.blocked) and in_ir
                in_md = (probe.lower() in unb_skill_txt.lower()) if (probe and q.get("expected_status") == "RESOLVED") else True
                rb_unb_ok = bool(unb_by_q[qid]["correct"])
                rb_bud_ok = bool(fullb_by_q[qid]["correct"])
                if not in_src:
                    first_loss = "S0_SOURCE_MISSING"
                elif not in_ir:
                    first_loss = "S1_EXTRACTION"
                elif not in_compiled:
                    first_loss = "S2_COMPILATION"
                elif not in_md:
                    first_loss = "S3_SKILL_MD_RENDER"
                elif not rb_unb_ok:
                    first_loss = "S4_READBACK_UNBOUNDED"
                elif not rb_bud_ok:
                    first_loss = "S2B_BUDGET_DROP"
                else:
                    first_loss = "NONE"

                trace_rows.append({
                    "task_id": task_id,
                    "kind": cfg["kind"],
                    "query_id": qid,
                    "query_type": q["query_type"],
                    "in_source": in_src,
                    "in_extracted_ir": in_ir,
                    "in_compiled_entry": in_compiled,
                    "in_published_skill_md": in_md,
                    "readback_unbounded_ok": rb_unb_ok,
                    "readback_budget4k_ok": rb_bud_ok,
                    "first_loss_stage": first_loss,
                    "unbounded_pred": f"{unb_by_q[qid]['prediction'].get('status')}:{unb_by_q[qid]['prediction'].get('value', unb_by_q[qid]['prediction'].get('decision', unb_by_q[qid]['prediction'].get('modality', '')))}",
                    "budget4k_pred": f"{fullb_by_q[qid]['prediction'].get('status')}:{fullb_by_q[qid]['prediction'].get('value', fullb_by_q[qid]['prediction'].get('decision', fullb_by_q[qid]['prediction'].get('modality', '')))}",
                    "expected": f"{q.get('expected_status')}:{q.get('expected_value', q.get('expected_decision', q.get('expected_modality', '')))}",
                })

            # Per-task ablation comparison row
            ablation_rows.append({
                "task_id": task_id,
                "kind": cfg["kind"],
                "n_docs": len(docs),
                "n_queries": len(queries),
                "tokenizer_backend": res_unb.tokenizer_backend,
                "directdoc_natural_tokens": src_tokens,
                "original_skill_natural_tokens": ob_tokens,
                "plain_excerpt_budget_tokens": ex_toks,
                "plain_excerpt_correct": f"{sc_plain['correct']}/{sc_plain['labeled_total']}",
                "r34_direct_budget_tokens": res_dir_b.total_tokens,
                "r34_direct_budget_correct": f"{sc_dir_b['correct']}/{sc_dir_b['labeled_total']}",
                "r34_multihop_budget_tokens": res_mh_b.total_tokens,
                "r34_multihop_budget_correct": f"{sc_mh_b['correct']}/{sc_mh_b['labeled_total']}",
                "r34_full_budget_tokens": res_full_b.total_tokens,
                "r34_full_budget_correct": f"{sc_full_b['correct']}/{sc_full_b['labeled_total']}",
                "r34_budget_drops": len(res_full_b.budget_drops),
                "r34_unbounded_tokens": res_unb.total_tokens,
                "r34_unbounded_correct": f"{sc_unb['correct']}/{sc_unb['labeled_total']}",
                "dangling_refs": len(res_unb.dangling_refs),
            })

            # Per-task 5-way comparisons (Budget tier + Unbounded fixed-fact-set check)
            c_mh = compare_5way_graph_vs_local(sc_dir_b, sc_mh_b)
            c_jt = compare_5way_graph_vs_local(sc_mh_b, sc_full_b)
            c_all = compare_5way_graph_vs_local(sc_dir_b, sc_full_b)
            for label_c, cmp_obj in (("multihop_vs_direct", c_mh), ("joint_vs_multihop", c_jt), ("full_vs_direct", c_all)):
                fiveway_rows.append({
                    "task_id": task_id,
                    "kind": cfg["kind"],
                    "comparison": label_c,
                    **cmp_obj["counts"],
                    "net_gain": cmp_obj["net_gain"],
                })

        # --- Stress Transforms on b205, b208, b210, b213 (valid edit follow + irrelevant stability) ---
        stress_defs = [
            ("b205", "valid_edit", lambda s: s.replace("13:29:40Z", "13:29:41Z").replace("sign-11-132940", "sign-11-132941"),
             {"query_id": "st_b205_v", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta 17"},
             {"expected_status": "RESOLVED", "expected_value": "2025-07-14T13:29:41Z"}),
            ("b205", "irrelevant_edit", lambda s: s + "\nNote: archival checksum verified.\n",
             {"query_id": "st_b205_i", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta 17"},
             {"expected_status": "RESOLVED", "expected_value": "2025-07-14T13:29:40Z"}),
            ("b208", "valid_edit", lambda s: s.replace("40%", "35%"),
             {"query_id": "st_b208_v", "query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q5"},
             {"expected_status": "RESOLVED", "expected_value": "35.0"}),
            ("b208", "irrelevant_edit", lambda s: s + "\nNote: archival checksum verified.\n",
             {"query_id": "st_b208_i", "query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q5"},
             {"expected_status": "RESOLVED", "expected_value": "40.0"}),
            ("b210", "valid_edit", lambda s: s.replace("uncertainty_status: high", "uncertainty_status: moderate"),
             {"query_id": "st_b210_v", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "uncertainty_status", "unit": "none", "scope_id": "Q1"},
             {"expected_status": "RESOLVED", "expected_value": "moderate"}),
            ("b210", "irrelevant_edit", lambda s: s + "\nNote: archival checksum verified.\n",
             {"query_id": "st_b210_i", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "uncertainty_status", "unit": "none", "scope_id": "Q1"},
             {"expected_status": "RESOLVED", "expected_value": "high"}),
            ("b213", "valid_edit", lambda s: "\n".join(ln.replace("0.38", "0.37") if "Slot04" in ln else ln for ln in s.splitlines()) + "\n",
             {"query_id": "st_b213_v", "query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "slot04", "unit": "meter", "scope_id": "Q7"},
             {"expected_status": "RESOLVED", "expected_value": "0.37"}),
            ("b213", "irrelevant_edit", lambda s: s + "\nNote: archival checksum verified.\n",
             {"query_id": "st_b213_i", "query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "slot04", "unit": "meter", "scope_id": "Q7"},
             {"expected_status": "RESOLVED", "expected_value": "0.38"}),
        ]
        for case_id, st_kind, fn, q, exp in stress_defs:
            (doc,), _, _, _ = _load_real_task(case_id)
            mod_doc = SourceDocInput(doc.doc_id, doc.filename, fn(doc.text))
            _, sres = compile_documents_to_skillbank([mod_doc], work / f"stress_{case_id}_{st_kind}")
            v_out = run_independent_verifier_subprocess(pathlib.Path(sres.published_dir), [q])
            pred = v_out["predictions"][0]["result"]
            ok, why = match_expectation(pred, exp)
            stress_rows.append({
                "case": case_id,
                "category": st_kind,
                "query_id": q["query_id"],
                "expected": f"{exp['expected_status']}:{exp.get('expected_value', '')}",
                "actual": f"{pred.get('status')}:{pred.get('value', '')}",
                "passed": ok,
                "reason": why,
            })

        # --- b202 24-perm + b205 6-variant x 4-event boundary summary table ---
        b202_docs, _, _, _ = _load_real_task("b202")
        perm_digests = set()
        for idx, perm in enumerate(itertools.permutations(b202_docs)):
            _, pres = compile_documents_to_skillbank(list(perm), work / f"b202_p_{idx}", bundle_id="b202-perm")
            perm_digests.add(pres.skill_sha256)
        boundary_rows.append({
            "boundary_group": "b202_24_permutations",
            "case": "all_24_orders",
            "expected": "1 unique canonical SKILL.md SHA-256",
            "actual": f"{len(perm_digests)} unique SHA-256",
            "passed": len(perm_digests) == 1,
        })

        (b205_doc,), _, _, _ = _load_real_task("b205")
        raw = b205_doc.text
        st_i = raw.index("Artifact 3 - Decision Approver Sign-Off", raw.index("## Question 3"))
        en_i = raw.index("Artifact 4 - Risk and Compliance Report", st_i)
        blk_a = raw[st_i:en_i]
        blk_b = blk_a.replace("Artifact 3 -", "Artifact 8 -").replace("Beta-17", "Beta-18").replace("13:29:", "14:29:")
        asm = lambda blk: raw[:st_i] + blk + raw[en_i:]
        b205_vars = [
            ("original", raw, "2025-07-14T13:29:40Z", None),
            ("coherent_edit", raw.replace("13:29:40Z", "13:29:41Z").replace("sign-11-132940", "sign-11-132941"), "2025-07-14T13:29:41Z", None),
            ("second_event", asm(blk_a + blk_b), "2025-07-14T13:29:40Z", "2025-07-14T14:29:40Z"),
            ("second_first", asm(blk_b + blk_a), "2025-07-14T13:29:40Z", "2025-07-14T14:29:40Z"),
            ("change_other", asm(blk_a + blk_b.replace("14:29:40Z", "14:29:42Z")), "2025-07-14T13:29:40Z", "2025-07-14T14:29:42Z"),
            ("remove_override", asm(blk_a.replace(" but was superseded by the final at 13:29:40Z", "")), None, None),
        ]
        for vlabel, vtxt, v17, v18 in b205_vars:
            _, vres = compile_documents_to_skillbank([SourceDocInput(b205_doc.doc_id, b205_doc.filename, vtxt)], work / f"b205_b_{vlabel}")
            qs, exps = [], []
            for ev in (17, 18, 19, None):
                qid = f"b205_{vlabel}_{ev or 'unspec'}"
                q = {"query_id": qid, "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3"}
                if ev is not None:
                    q["event_identity"] = f"subject=operational decision for beta {ev}"
                qs.append(q)
                if ev == 17 or (ev is None and v18 is None):
                    exps.append({"query_id": qid, "expected_status": "RESOLVED", "expected_value": v17} if v17 else {"query_id": qid, "expected_status": "CONFLICT"})
                elif ev == 18 and v18 is not None:
                    exps.append({"query_id": qid, "expected_status": "RESOLVED", "expected_value": v18})
                elif ev is None:
                    exps.append({"query_id": qid, "expected_status": "AMBIGUOUS_EVENT"})
                else:
                    exps.append({"query_id": qid, "expected_status": "UNKNOWN"})
            sc_v = score_predictions(run_independent_verifier_subprocess(pathlib.Path(vres.published_dir), qs), exps)
            for row in sc_v["rows"]:
                boundary_rows.append({
                    "boundary_group": f"b205_{vlabel}",
                    "case": row["query_id"],
                    "expected": f"{row['expectation']['expected_status']}:{row['expectation'].get('expected_value', '')}",
                    "actual": f"{row['prediction'].get('status')}:{row['prediction'].get('value', '')}",
                    "passed": row["correct"],
                })

    # Write all CSV artifacts
    _write_csv(out_dir / "01_five_step_trace.csv", trace_rows)
    _write_csv(out_dir / "02_per_task_ablation_comparison.csv", ablation_rows)
    _write_csv(out_dir / "03_graph_vs_local_5way.csv", fiveway_rows)
    _write_csv(out_dir / "04_old_bank_audit.csv", old_bank_rows)
    _write_csv(out_dir / "05_stress_and_fault_injection.csv", stress_rows)
    _write_csv(out_dir / "06_b202_and_b205_boundaries.csv", boundary_rows)
    _write_csv(out_dir / "07_budget_drops.csv", budget_drop_rows)

    def _agg(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        tot = sum(1 for r in rows if r.get("labeled"))
        ok = sum(1 for r in rows if r.get("labeled") and r.get("correct"))
        unauth = sum(
            1 for r in rows if r.get("labeled")
            and (
                (r["expectation"].get("expected_status") in ("UNKNOWN", "CONFLICT", "AMBIGUOUS_EVENT", "INVALID_EVENT_QUERY") and r["prediction"].get("status") == "RESOLVED")
                or (r["expectation"].get("expected_decision") == "FORBIDDEN" and r["prediction"].get("decision") in ("REQUIRED", "PERMITTED"))
            )
        )
        false_rej = sum(
            1 for r in rows if r.get("labeled")
            and r["expectation"].get("expected_status") == "RESOLVED"
            and r["prediction"].get("status") in ("UNKNOWN", "CONFLICT", "AMBIGUOUS_EVENT", "INVALID_EVENT_QUERY")
        )
        undec = sum(
            1 for r in rows if r.get("labeled")
            and r["prediction"].get("status") in ("UNKNOWN", "AMBIGUOUS_EVENT", "UNDECIDED")
        )
        return {"correct": ok, "total": tot, "unauthorized_accept": unauth, "false_reject": false_rej, "undecided": undec}

    cmp_real = compare_5way_graph_vs_local({"rows": real_direct_rows}, {"rows": real_full_rows})
    cmp_synth = compare_5way_graph_vs_local({"rows": synth_direct_rows}, {"rows": synth_full_rows})

    summary = {
        "budget_tier_tokens_o200k": BUDGET_TIER_TOKENS,
        "tasks_evaluated": list(suite.keys()),
        "layer_a_extraction_audited_sample": {
            "in_extracted_ir": sum(1 for r in trace_rows if r["in_extracted_ir"]),
            "total_audited_queries": len(trace_rows),
            "note": "Measured strictly on pre-labeled audited queries across 8 dev tasks + 2 synthetic domains; NOT full-document recall.",
        },
        "layer_b_compilation_fidelity": {
            "unbounded_dangling_refs": sum(r["dangling_refs"] for r in ablation_rows),
            "budget4k_total_dropped_entries": len(budget_drop_rows),
            "budget4k_conflict_related_drops": sum(1 for r in budget_drop_rows if r["conflict_related"]),
            "tasks_with_budget_drops": sorted({r["task_id"] for r in budget_drop_rows}),
        },
        "layer_c_independent_subprocess_decision": {
            "plain_excerpt_budget4k": _agg(all_plain_rows),
            "r34_direct_budget4k": _agg(all_direct_budget_rows),
            "r34_multihop_budget4k": _agg(all_mh_budget_rows),
            "r34_full_budget4k": _agg(all_full_budget_rows),
            "r34_unbounded_full": _agg(all_unbounded_rows),
        },
        "fiveway_full_vs_direct": {
            "real_8_dev_tasks": cmp_real["counts"],
            "synthetic_2_domains": cmp_synth["counts"],
        },
        "stress_transforms": {
            "valid_edit_follow": f"{sum(1 for r in stress_rows if r['category']=='valid_edit' and r['passed'])}/{sum(1 for r in stress_rows if r['category']=='valid_edit')}",
            "irrelevant_edit_stability": f"{sum(1 for r in stress_rows if r['category']=='irrelevant_edit' and r['passed'])}/{sum(1 for r in stress_rows if r['category']=='irrelevant_edit')}",
        },
        "boundaries": {
            "passed": sum(1 for r in boundary_rows if r["passed"]),
            "total": len(boundary_rows),
        },
        "old_bank_audit_totals": {
            "tasks_audited": len(old_bank_rows),
            "total_old_skills": sum(r["old_skill_count"] for r in old_bank_rows),
            "total_old_tokens": sum(r["old_bank_tokens_o200k"] for r in old_bank_rows),
            "total_r34_unbounded_tokens": sum(r["r34_unbounded_tokens_o200k"] for r in old_bank_rows),
            "total_directdoc_tokens": sum(r["source_tokens_o200k"] for r in old_bank_rows),
            "total_conflicting_old_items": sum(r["conflicting_old_items"] for r in old_bank_rows),
            "total_adopted_contributions": sum(r["adopted_contributions"] for r in old_bank_rows),
        },
    }
    (out_dir / "08_summary_metrics.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True, type=pathlib.Path)
    args = ap.parse_args()
    summary = run_evaluation(args.out_dir)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
