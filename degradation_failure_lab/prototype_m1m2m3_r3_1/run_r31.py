"""CLI Runner for R3.1 Real-Document Relation Validation, 4x4 Perturbations,
10 Adversarial Probe Regressions, Un-Peeked 35-Doc Migration Check & Fair 3-Method Comparison.

Zero network calls, zero paid APIs, zero edits to R1/R2/R3/official AutoSkill-main/Oracle.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import pathlib
import sys
from typing import Any, Dict, List

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
if str(LAB_ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT_DEFAULT))

from prototype_m1m2m3_r3_1.extractor import parse_document_r31
from prototype_m1m2m3_r3_1.schema import PrecedenceEdge
from prototype_m1m2m3_r3_1.skill_codec import parse_r31_skillbank, render_r31_markdown, verify_r31_roundtrip
from prototype_m1m2m3_r3_1.solver import METHODS, execute_r31_query

# Explicitly declare which cases were inspected during R3/R3.1 development!
DEV_INSPECTED_CASES = {"b207", "b208", "b210", "b217", "b218", "b219"}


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


def _roundtrip(text: str, extra_manual_edges: List[Dict[str, Any]] = ()):
    ir = parse_document_r31(text)
    for me in extra_manual_edges:
        ir.precedence_edges.append(PrecedenceEdge(**me))
    md = "# Skill\n" + render_r31_markdown(ir)
    parsed = parse_r31_skillbank({"anon_skill": md})
    ok = verify_r31_roundtrip(ir, parsed)
    if not ok:
        raise AssertionError("R3.1 round-trip fidelity failed!")
    return parsed, md


def load_all_41_sources(lab: pathlib.Path) -> List[Dict[str, Any]]:
    def read_jsonl(rel):
        p = lab / "data/manifests/sgb" / (rel + ".jsonl")
        return [json.loads(s) for s in p.read_text(encoding="utf-8-sig").splitlines() if s.strip()]

    seen = {r["task_key"]: r for k in ("b1/task_bindings.v1", "b2/original_bank_registry.v1", "b2/zero_skill_runs.v1") for r in read_jsonl(k)}
    docs = []
    for task in read_jsonl("tasks"):
        if task["task_key"] not in seen:
            continue
        binding = seen[task["task_key"]]
        case = binding.get("b2_case") or binding["generator_case_id"]
        for src in task["sources"]:
            meta = json.loads((lab / src["manifest"]).read_text(encoding="utf-8-sig"))
            p = (lab / meta["local_path"]).resolve()
            raw = p.read_bytes()
            h = sha256(raw).hexdigest()
            if h != src["sha256"]:
                raise ValueError(f"Hash mismatch on {case}/{src['source_id']}")
            docs.append({
                "case": case,
                "task_id": task["original_task_id"],
                "bundle_id": task["source_bundle_id"],
                "doc_type": task["source_type"],
                "source_id": src["source_id"],
                "file": p.name,
                "sha256": h,
                "split": "DEV_INSPECTED" if case in DEV_INSPECTED_CASES else "UNINSPECTED_MIGRATION_CHECK",
                "text": raw.decode("utf-8-sig").replace("\r\n", "\n"),
            })
    return docs


def run_real_4_dev_end_to_end_and_perturbations(docs_by_case: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Validate b210, b208, b217, b219 end-to-end (real doc -> rendered SKILL.md -> 3 methods) + 4 perturbations each."""
    rows = []
    samples = {}

    def eval_one(case: str, pert: str, text: str, query: Dict[str, Any], expected_status: str, expected_val: str):
        parsed, md = _roundtrip(text)
        if pert == "real_original":
            samples[case] = md
        for m in METHODS:
            res = execute_r31_query(parsed, query, method=m)
            act_v = str(res.get("value"))
            ok = (res["status"] == expected_status) and (act_v == expected_val)
            rows.append({
                "source_group": "REAL_DEV" if pert == "real_original" else "REAL_PERTURBED",
                "case": case,
                "perturbation": pert,
                "method": m,
                "edges_extracted": len(parsed.precedence_edges),
                "edges_used_count": len(res.get("edges_used", [])),
                "expected": f"{expected_status}:{expected_val}",
                "actual": f"{res['status']}:{act_v}",
                "reason": res.get("reason"),
                "passed": ok,
            })

    # 1. b210: DATA_PACKET elided-subject 'supersedes v1' -> uncertainty_status resolves to 'high' (v2)
    b210_txt = docs_by_case["b210"]["text"]
    q_b210 = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "uncertainty_status", "unit": "none", "scope_id": "Q1"}
    eval_one("b210", "real_original", b210_txt, q_b210, "RESOLVED", "high")
    eval_one("b210", "unrelated_attachment", b210_txt.replace("Artifact 3 — Feasibility", "Artifact 99 — Sensor Log v9\n- dummy_metric: 123\n\nArtifact 3 — Feasibility", 1), q_b210, "RESOLVED", "high")
    eval_one("b210", "same_name_version_other_scope", b210_txt + "\n## Question 99\n[Artifacts]\nArtifact 1 — Sensor Packet v1\n- uncertainty_status: low\nArtifact 2 — Sensor Packet v2\n- uncertainty_status: medium\n- instruction: supersedes v1\n", q_b210, "RESOLVED", "high")
    eval_one("b210", "reverse_override", b210_txt.replace("- instruction: supersedes v1", "", 1).replace("- note: Prior to late sensor ingestion", "- instruction: supersedes v2", 1), q_b210, "RESOLVED", "stable")
    eval_one("b210", "delete_evidence", b210_txt.replace("- instruction: supersedes v1", "", 1), q_b210, "CONFLICT", "None")

    # 2. b208: NORMATIVE_POLICY explicit numeric percentage cap (40% supersedes 50%)
    # Locate which Question contains L728 dynamically from text (no hardcoded scope assumptions outside query)
    b208_txt = docs_by_case["b208"]["text"]
    # Find scope of L728 in b208 dynamically via its parsed PERCENT_CAP claim ONLY for constructing query scope_id
    ir208 = parse_document_r31(b208_txt)
    b208_caps = [c for c in ir208.claims if c.claim_kind == "PERCENT_CAP" and c.line in (730, 734)]
    b208_scope = b208_caps[0].scope_id if b208_caps else "GLOBAL"
    b208_tgt = b208_caps[0].target_object if b208_caps else "anglophone"
    q_b208 = {"query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": b208_tgt, "unit": "percent", "scope_id": b208_scope}
    eval_one("b208", "real_original", b208_txt, q_b208, "RESOLVED", "40.0")
    eval_one("b208", "unrelated_attachment", b208_txt.replace("Artifact 2 — Acquisition Notices Digest", "Artifact 99 — Lighting Memo v8\n- Budget cap: 90%\n\nArtifact 2 — Acquisition Notices Digest", 1), q_b208, "RESOLVED", "40.0")
    eval_one("b208", "same_name_version_other_scope", b208_txt + "\n## Question 99\n[Artifacts]\nArtifact 1 — Directive Memo (v5)\n- Balance: No more than 75% from Regional works.\n", q_b208, "RESOLVED", "40.0")
    eval_one("b208", "reverse_override", b208_txt.replace("superseded by the 40% cap", "supersedes the 40% cap", 1), q_b208, "RESOLVED", "50.0")
    eval_one("b208", "delete_evidence", b208_txt.replace("that slide is outdated and superseded by the 40% cap.", "that slide is still circulating.", 1), q_b208, "CONFLICT", "None")

    # 3. b217: EVENT_LOG timestamped status supersession (LIMIT supersedes earlier entries TEMP CLEAR & HOLD)
    b217_txt = docs_by_case["b217"]["text"]
    ir217 = parse_document_r31(b217_txt)
    b217_evs = [c for c in ir217.claims if c.claim_kind == "EVENT_ENTRY" and 640 <= c.line <= 645]
    b217_scope = b217_evs[0].scope_id if b217_evs else "GLOBAL"
    q_b217 = {"query_type": "claim_resolution", "claim_kind": "EVENT_ENTRY", "target_object": "event_status", "unit": "status", "scope_id": b217_scope}
    eval_one("b217", "real_original", b217_txt, q_b217, "RESOLVED", "LIMIT")
    eval_one("b217", "unrelated_attachment", b217_txt.replace("Artifact 2 — Scoring Summary v2", "Artifact 99 — Noise Summary v9\n- note: ok\n\nArtifact 2 — Scoring Summary v2", 1), q_b217, "RESOLVED", "LIMIT")
    eval_one("b217", "same_name_version_other_scope", b217_txt + "\n## Question 99\n[Artifacts]\nArtifact 1 — Audit Log\n- 2025-07-12 10:00: OPEN.\n- 2025-07-12 09:00: CLOSED.\nNotes: OPEN supersedes earlier entries.\n", q_b217, "RESOLVED", "LIMIT")
    eval_one("b217", "reverse_override", b217_txt.replace("2025-07-12 08:58: TEMP CLEAR", "2025-07-12 09:30: TEMP CLEAR", 1).replace("Notes: LIMIT supersedes earlier entries.", "Notes: TEMP CLEAR supersedes earlier entries.", 1), q_b217, "RESOLVED", "TEMP CLEAR")
    eval_one("b217", "delete_evidence", b217_txt.replace("Notes: LIMIT supersedes earlier entries.", "Notes: See Artifact 7 for timing.", 1), q_b217, "CONFLICT", "None")

    # 4. b219: DECISION_PACKAGE same-attempt replacement (Artifact 4 for Attempt 2 does NOT override Attempt 1!)
    b219_txt = docs_by_case["b219"]["text"]
    ir219 = parse_document_r31(b219_txt)
    b219_pkgs = [c for c in ir219.claims if c.claim_kind == "DECISION_RECORD" and 228 <= c.line <= 241]
    b219_scope = b219_pkgs[0].scope_id if b219_pkgs else "GLOBAL"
    q_b219_att2 = {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": b219_scope, "event_scope": "Attempt 2"}
    eval_one("b219", "real_original", b219_txt, q_b219_att2, "RESOLVED", "artifact-4")
    # Add an earlier OFFICIAL Attempt 2 package -> Artifact 4 supersedes it via RECORD_SUPERSESSION!
    prior_att2 = "Artifact 3B — Decision Package (Official)\nHeader: Event: Men’s 83 kg — Squat — Attempt 2 — Athlete: Ivan Petrescu — 215.0 kg\nVotes: Side L: Good; Side R: Good\n\n"
    b219_with_prior = b219_txt.replace("Artifact 4 — Decision Package", prior_att2 + "Artifact 4 — Decision Package", 1)
    eval_one("b219", "same_attempt_prior_superseded", b219_with_prior, q_b219_att2, "RESOLVED", "artifact-4")
    eval_one("b219", "same_attempt_delete_evidence", b219_with_prior.replace("TD Note: This package supersedes any prior versions for this attempt.", "TD Note: Posted for review.", 1), q_b219_att2, "CONFLICT", "None")
    # Different attempt (Attempt 1 Official) MUST NOT be superseded by Attempt 2's package!
    att1_off = "Artifact 3A — Decision Package (Official)\nHeader: Event: Men’s 83 kg — Bench — Attempt 1 — Athlete: P. Ivan — 215.0 kg\n\n"
    b219_att1 = b219_txt.replace("Artifact 4 — Decision Package", att1_off + "Artifact 4 — Decision Package", 1)
    q_b219_att1 = {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": b219_scope, "event_scope": "Attempt 1"}
    eval_one("b219", "cross_attempt_no_pollution", b219_att1, q_b219_att1, "RESOLVED", "artifact-3A")

    return {"rows": rows, "samples": samples}


def run_adversarial_and_joint_suite() -> List[Dict[str, Any]]:
    """Run all 10 adversarial.py probes + extra condition/completeness/joint/multihop/cycle controls across all 3 methods."""
    cases = []

    def add(cid, source_group, edge_mode, src, query, exp_status, exp_val, manual_edges=()):
        cases.append((cid, source_group, edge_mode, src, query, exp_status, exp_val, manual_edges))

    policy = "# Policy\nManual v1: Maximum allowed age threshold for sample jar: 10 days.\nManual v2: Maximum allowed age threshold for sample jar: 20 days.\n"
    q = {"query_type": "threshold_check", "target_object": "sample jar", "unit": "day", "scope_id": "GLOBAL"}

    # --- 10 probes from adversarial.py + condition satisfied/unsatisfied/missing + completeness OPEN ---
    add("ADV-01_plain_control", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", policy + "Version v2 overrides Version v1.\n", q, "RESOLVED", "20.0")
    add("ADV-02_denial", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", policy + "It is false that Version v2 overrides Version v1.\n", q, "CONFLICT", "None")
    add("ADV-03_cond_missing", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", q, "UNKNOWN", "None")
    add("ADV-03b_cond_satisfied", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"blue label": True}}, "RESOLVED", "20.0")
    add("ADV-03c_cond_unsatisfied", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", policy + "Only if the jar has a blue label, Version v2 overrides Version v1.\n", {**q, "conditions": {"blue label": False}}, "CONFLICT", "None")
    add("ADV-04_self_loop", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", policy.split("Manual v2")[0] + "Version v1 overrides Version v1.\n", q, "CONFLICT", "None")

    one = "# User Questions\n## Question 1\n[Artifacts]\nArtifact 1 — Policy (v1)\nMaximum allowed age threshold for sample jar: 10 days.\n"
    two = "## Question 2\n[Artifacts]\nArtifact 1 — Policy (v1)\nMaximum allowed age threshold for cargo box: 55 days.\nArtifact 2 — Policy (v2)\nMaximum allowed age threshold for cargo box: 60 days.\nVersion v2 overrides Version v1.\n"
    add("ADV-05_q1_control", "SYNTHETIC_ADVERSARIAL", "NONE", one, {**q, "scope_id": "Q1"}, "RESOLVED", "10.0")
    add("ADV-06_other_scope_edge", "SYNTHETIC_ADVERSARIAL", "AUTO_EXTRACTED", one + two, {**q, "scope_id": "Q1"}, "RESOLVED", "10.0")
    # Preserve R3-11 negative control: edge declared INSIDE Q1 referencing missing v2 in Q1 -> UNKNOWN!
    add("REG-R3-11_broken_endpoint_in_q1", "SYNTHETIC_MANUAL_CONTROL", "MANUAL_FIXTURE", one + two, {**q, "scope_id": "Q1"}, "UNKNOWN", "None",
        manual_edges=[{"edge_id": "M1", "edge_kind": "POLICY_OVERRIDE", "scope_id": "Q1", "target_object": "any", "winner_ref": "v2", "loser_ref": "v1", "polarity": "AFFIRMATIVE", "condition": None, "event_scope": None, "evidence_quote": "Q1 broken ref", "evidence_line": 1, "edge_source": "MANUAL_FIXTURE", "eligible": True}])

    q1_st = "# User Questions\n## Question 1\n[Artifacts]\nArtifact 1 — Travel Policy\nOnly the Station Clerk issues the Travel Permit.\nDraft permits are eligible.\n"
    q2_st = "## Question 2\n[Artifacts]\nArtifact 2 — Policy\nDraft permits must be rejected.\n"
    qp = {"query_type": "package_selection", "target_object": "Travel Permit", "scope_id": "Q1", "decision_packages": [{"package_id": "a", "source_role": "Station Clerk", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}}]}
    add("ADV-07_status_control", "SYNTHETIC_ADVERSARIAL", "NONE", q1_st, qp, "RESOLVED", "a")
    add("ADV-08_other_scope_status", "SYNTHETIC_ADVERSARIAL", "NONE", q1_st + q2_st, qp, "RESOLVED", "a")

    # --- Pure Algorithmic Separators: Multi-hop withdrawn bridge, Cycles, True Joint Solving ---
    dep_chain = (
        "# Policy\n"
        "Manual v1: Maximum allowed age threshold for reagent pack: 10 days.\n"
        "Manual v2 (deprecated): Maximum allowed age threshold for reagent pack: 20 days.\n"
        "Manual v3: Maximum allowed age threshold for reagent pack: 30 days.\n"
        "Version v2 overrides Version v1.\nVersion v3 overrides Version v2.\n"
    )
    add("GRAPH-01_withdrawn_bridge", "SYNTHETIC_GRAPH", "AUTO_EXTRACTED", dep_chain, {"query_type": "threshold_check", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL"}, "RESOLVED", "30.0")
    cyc_doc = policy + "Version v1 overrides Version v2.\nVersion v2 overrides Version v1.\n"
    add("GRAPH-02_policy_cycle", "SYNTHETIC_GRAPH", "AUTO_EXTRACTED", cyc_doc, q, "CONFLICT", "None")

    jt = (
        "# Policy\nBoth approval_limit and escalation_window must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for approval_limit: 10 days.\n"
        "Manual v2: Maximum allowed age threshold for approval_limit: 20 days.\n"
        "Manual v2: Maximum allowed age threshold for escalation_window: 7 days.\n"
    )
    jq = {"query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "CLOSED", "field_a": {"target_object": "approval_limit", "unit": "day"}, "field_b": {"target_object": "escalation_window", "unit": "day"}}
    add("ADV-09_joint_unique_closed", "SYNTHETIC_JOINT", "AUTO_EXTRACTED", jt, jq, "RESOLVED", "20.0|7.0|v2")
    add("ADV-09b_joint_unique_open_incomplete", "SYNTHETIC_JOINT", "AUTO_EXTRACTED", jt, {**jq, "candidate_completeness": "OPEN"}, "UNKNOWN", "None")
    add("ADV-10_joint_ambiguous_closed", "SYNTHETIC_JOINT", "AUTO_EXTRACTED", jt + "Manual v1: Maximum allowed age threshold for escalation_window: 5 days.\n", jq, "CONFLICT", "None")
    jt_incons = (
        "# Policy\nBoth approval_limit and escalation_window must follow the same active policy version.\n"
        "Manual v1: Maximum allowed age threshold for approval_limit: 10 days.\n"
        "Manual v1: Maximum allowed age threshold for escalation_window: 5 days.\n"
        "Manual v2: Maximum allowed age threshold for approval_limit: 20 days.\nVersion v2 overrides Version v1.\n"
    )
    add("JOINT-03_inconsistent_versions", "SYNTHETIC_JOINT", "AUTO_EXTRACTED", jt_incons, jq, "CONFLICT", "None")
    jt_indep = jt_incons.replace("Both approval_limit and escalation_window must follow the same active policy version.\n", "")
    add("JOINT-04_independent_control", "SYNTHETIC_JOINT", "AUTO_EXTRACTED", jt_indep, jq, "RESOLVED", "20.0|5.0|None")

    rows = []
    for cid, grp, emode, src, query, exp_st, exp_val, medges in cases:
        parsed, _ = _roundtrip(src, medges)
        for m in METHODS:
            res = execute_r31_query(parsed, query, method=m)
            if query["query_type"] == "joint_decision":
                act_v = f"{res['value_a']}|{res['value_b']}|{res['joint_version']}" if res["status"] == "RESOLVED" else "None"
            elif query["query_type"] == "package_selection":
                act_v = str(res.get("source_package_id"))
            else:
                act_v = str(res.get("value"))
            ok = (res["status"] == exp_st) and (act_v == exp_val)
            rows.append({
                "case_id": cid, "source_group": grp, "edge_mode": emode, "method": m,
                "expected": f"{exp_st}:{exp_val}", "actual": f"{res['status']}:{act_v}",
                "reason": res.get("reason"), "passed": ok,
            })
    return rows


def run_frozen_41_doc_migration_scan(docs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Run frozen R3.1 extractor across ALL 41 real documents, strictly separating DEV_INSPECTED vs UNINSPECTED_MIGRATION_CHECK."""
    inv_rows = []
    extracted_edges_rows = []

    for d in docs:
        ir = parse_document_r31(d["text"])
        md = "# Skill\n" + render_r31_markdown(ir)
        parsed = parse_r31_skillbank({"card": md})
        fid = verify_r31_roundtrip(ir, parsed)
        ek_counts = Counter(e.edge_kind for e in parsed.precedence_edges)
        inv_rows.append({
            "case": d["case"], "split": d["split"], "doc_type": d["doc_type"], "bundle_id": d["bundle_id"],
            "source_id": d["source_id"], "file": d["file"], "sha256_16": d["sha256"][:16],
            "claims": len(parsed.claims),
            "edges_total": len(parsed.precedence_edges),
            "edges_policy_override": ek_counts["POLICY_OVERRIDE"],
            "edges_data_update": ek_counts["DATA_UPDATE"],
            "edges_log_status_update": ek_counts["LOG_STATUS_UPDATE"],
            "edges_record_supersession": ek_counts["RECORD_SUPERSESSION"],
            "joint_couplings": len(parsed.joint_couplings),
            "roundtrip_ok": fid,
        })
        for e in parsed.precedence_edges:
            extracted_edges_rows.append({
                "case": d["case"], "split": d["split"], "bundle_id": d["bundle_id"], "source_id": d["source_id"],
                "edge_id": e.edge_id, "edge_kind": e.edge_kind, "scope_id": e.scope_id,
                "target_object": e.target_object, "winner": e.winner_ref, "loser": e.loser_ref,
                "polarity": e.polarity, "condition": e.condition, "event_scope": e.event_scope,
                "line": e.evidence_line, "quote": e.evidence_quote,
            })

    summary = {}
    for sp in ("ALL", "DEV_INSPECTED", "UNINSPECTED_MIGRATION_CHECK"):
        sub = inv_rows if sp == "ALL" else [r for r in inv_rows if r["split"] == sp]
        summary[sp] = {
            "documents": len(sub),
            "tasks": len({r["case"] for r in sub}),
            "docs_with_edges": sum(r["edges_total"] > 0 for r in sub),
            "total_edges": sum(r["edges_total"] for r in sub),
            "edges_by_kind": {
                "POLICY_OVERRIDE": sum(r["edges_policy_override"] for r in sub),
                "DATA_UPDATE": sum(r["edges_data_update"] for r in sub),
                "LOG_STATUS_UPDATE": sum(r["edges_log_status_update"] for r in sub),
                "RECORD_SUPERSESSION": sum(r["edges_record_supersession"] for r in sub),
            },
            "joint_couplings": sum(r["joint_couplings"] for r in sub),
            "roundtrip_failures": sum(not r["roundtrip_ok"] for r in sub),
        }
    return {"inventory": inv_rows, "edges": extracted_edges_rows, "summary": summary}


def main() -> int:
    ap = argparse.ArgumentParser(description="Run R3.1 real-doc extraction, fair 3-method validation & 41-doc migration check.")
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    skills_dir = out / "rendered_real_skills"
    skills_dir.mkdir(parents=True, exist_ok=True)

    docs = load_all_41_sources(lab)
    docs_by_case = {d["case"]: d for d in docs if d["doc_type"] == "domain_knowledge_doc"}

    real4 = run_real_4_dev_end_to_end_and_perturbations(docs_by_case)
    adv_joint = run_adversarial_and_joint_suite()
    mig = run_frozen_41_doc_migration_scan(docs)

    for cname, md in real4["samples"].items():
        (skills_dir / f"{cname}_r31_rendered_skill.md").write_text(md, encoding="utf-8")

    write_csv(out / "02_真实4任务端到端及扰动验证.csv", real4["rows"])
    write_csv(out / "03_10项对抗探针与联合求解三方法对照.csv", adv_joint)
    write_csv(out / "04_41份真实源文R31抽取与迁移清点.csv", mig["inventory"])
    write_csv(out / "05_41份真实源文抽取边证据明细.csv", mig["edges"])

    # Compute clean 3-method comparison summary on both real4 and adv_joint
    def summarize(rows_list):
        out_m = {}
        for m in METHODS:
            sub = [r for r in rows_list if r["method"] == m]
            out_m[m] = {"passed": sum(r["passed"] for r in sub), "total": len(sub)}
        return out_m

    summary = {
        "real4_dev_and_perturbations": summarize(real4["rows"]),
        "adversarial_graph_joint_suite": summarize(adv_joint),
        "migration_41_docs": mig["summary"],
        "input_hashes_4_dev": {c: docs_by_case[c]["sha256"] for c in ("b208", "b210", "b217", "b219")},
    }
    (out / "06_R31汇总统计与哈希清单.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== R3.1 OFFLINE EVALUATION SUMMARY ===")
    print("Real 4 Dev + Perturbations (19 cases x 3 methods):", summary["real4_dev_and_perturbations"])
    print("Adversarial + Graph + Joint Suite (18 cases x 3 methods):", summary["adversarial_graph_joint_suite"])
    print("41-Doc Frozen Extractor Scan:", json.dumps(mig["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
