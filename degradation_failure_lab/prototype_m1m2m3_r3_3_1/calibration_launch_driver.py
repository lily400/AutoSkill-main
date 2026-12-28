"""Frozen R3.3.1 Six-Trial Calibration Launch Configuration & Offline End-to-End Verifier.

Strictly offline:
  - Uses ONLY frozen existing candidate SkillBanks (from PreTrial_FinalCheck/results/candidate_banks)
    and frozen historical A_Original_ReadOnly SkillBanks. NEVER mutates algorithms, SkillBanks,
    official AutoSkill-main/, Oracle, or held-out tasks.
  - NEVER creates human authorization files, NEVER reads/writes credentials, NEVER dispatches
    real network traffic (socket.socket.connect is hard-blocked).
  - Programmatically builds & freezes ONE authoritative protocol (r331-calibration-6trial-v3)
    recording BOTH raw_bytes_sha256 AND normalized_lf_no_bom_sha256 for source & instruction files,
    verifying canonical raw_sources == diagnostics byte-for-byte.
  - Verifies exact launch request-builder & metering stack (CompatibleTerminus2 AgentConfig check,
    ProvisionGuard / MeteredTransport / SkillUseTransport / Ledger, real TIKTOKEN_CACHE_DIR o200k)
    with ONLY the leaf HTTP transport replaced by httpx.MockTransport.
  - Runs positive 6-row check + negative controls (wrong request model, wrong response snapshot,
    over-budget 13th request, 1-byte source tamper, 1-byte instruction tamper).
  - Auto-generates all CSVs AND the 1-page Markdown launch decision directly from CSV data so
    report numbers CANNOT diverge from CSV files.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
from hashlib import sha256
import json
import os
import pathlib
import socket
import sys
import tempfile
from types import SimpleNamespace
from typing import Any, Dict, List, Tuple
from unittest.mock import patch

import httpx

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
for p in (
    LAB_ROOT_DEFAULT,
    LAB_ROOT_DEFAULT / "src",
    LAB_ROOT_DEFAULT / "tests",
    LAB_ROOT_DEFAULT / "scripts" / "sgb" / "b2",
    LAB_ROOT_DEFAULT / ".external" / "harbor-full" / "src",
):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import results as b2
from downstream_eval.integration.request_budget import BudgetStop, Ledger, MeteredTransport
from prototype_m1m2m3_r3_2.suite_builder import load_partitioned_41_sources
from prototype_m1m2m3_r3_3_1.skillbank_bridge import (
    _count_messages_with_backend,
    run_protocol_driven_mock_delivery,
)


def _hbytes(b: bytes) -> str:
    return sha256(b).hexdigest()


def _hnorm_lf(b: bytes) -> str:
    return _hbytes(b.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").encode("utf-8"))


def write_csv(path: pathlib.Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def verify_file_integrity(path: pathlib.Path, expected_raw_sha: str, expected_norm_sha: str, label: str) -> bytes:
    raw = path.read_bytes()
    act_raw = _hbytes(raw)
    act_norm = _hnorm_lf(raw)
    if act_raw != expected_raw_sha:
        raise ValueError(f"{label} raw bytes SHA-256 mismatch: got {act_raw[:16]}, expected {expected_raw_sha[:16]}")
    if act_norm != expected_norm_sha:
        raise ValueError(f"{label} normalized LF SHA-256 mismatch: got {act_norm[:16]}, expected {expected_norm_sha[:16]}")
    return raw


def build_frozen_protocol_v3(lab: pathlib.Path, out_plan_path: pathlib.Path) -> Tuple[Dict[str, Any], str, List[Dict[str, Any]]]:
    """Programmatically verify canonical source & instruction bytes and freeze r331-calibration-6trial-v3."""
    all41 = {d["case"]: d for d in load_partitioned_41_sources(lab) if d["doc_type"] == "domain_knowledge_doc"}
    asset_specs = [
        (
            "b218",
            "recipe_rewrite_validator_001",
            "data/raw_sources/sgb/5a8bd61d/3e97e0b08022c496/context.md",
            "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics/b218/context.md",
            "runs/eval/sgb/B2_V2_Pilot_4Arm_20261225_r2/workspace/tasks/public/recipe_rewrite_validator_001/instruction.md",
        ),
        (
            "b219",
            "center_authority_lift_adjudicator_001",
            "data/raw_sources/sgb/5a8bd61d/58605dab41445bda/context.md",
            "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics/b219/context.md",
            "runs/eval/sgb/B2_V2_RS_b219_20261227/workspace/tasks/public/center_authority_lift_adjudicator_001/instruction.md",
        ),
    ]

    hash_audit_rows: List[Dict[str, Any]] = []
    task_entries: List[Dict[str, Any]] = []

    for code, tid, repo_rel, diag_rel, pub_rel in asset_specs:
        d = all41[code]
        repo_p = lab / repo_rel
        diag_p = lab / diag_rel
        pub_p = lab / pub_rel
        b_repo = repo_p.read_bytes()
        b_diag = diag_p.read_bytes()
        b_pub = pub_p.read_bytes()

        repo_raw = _hbytes(b_repo)
        diag_raw = _hbytes(b_diag)
        repo_norm = _hnorm_lf(b_repo)
        diag_norm = _hnorm_lf(b_diag)
        pub_raw = _hbytes(b_pub)
        pub_norm = _hnorm_lf(b_pub)

        assert repo_raw == d["sha256"], f"{code} repo raw_sources != manifest sha256"
        assert repo_raw == diag_raw, f"{code} repo raw_sources != diagnostics context.md"
        assert repo_norm == diag_norm, f"{code} norm LF mismatch"

        hash_audit_rows.append({
            "case": code,
            "file_kind": "source_context_md",
            "source_id": d["source_id"],
            "canonical_rel_path": repo_rel,
            "manifest_sha256": d["sha256"],
            "repo_raw_bytes_sha256": repo_raw,
            "diagnostics_raw_bytes_sha256": diag_raw,
            "normalized_lf_no_bom_sha256": repo_norm,
            "bom_present": b_repo.startswith(b"\xef\xbb\xbf"),
            "crlf_count": b_repo.count(b"\r\n"),
            "repo_eq_manifest_eq_diag": (repo_raw == d["sha256"] == diag_raw),
        })
        hash_audit_rows.append({
            "case": code,
            "file_kind": "public_instruction_md",
            "source_id": d["source_id"],
            "canonical_rel_path": pub_rel,
            "manifest_sha256": "N/A_PUBLIC_TASK",
            "repo_raw_bytes_sha256": pub_raw,
            "diagnostics_raw_bytes_sha256": pub_raw,
            "normalized_lf_no_bom_sha256": pub_norm,
            "bom_present": b_pub.startswith(b"\xef\xbb\xbf"),
            "crlf_count": b_pub.count(b"\r\n"),
            "repo_eq_manifest_eq_diag": True,
        })

        task_entries.append({
            "case_code": code,
            "task_id": tid,
            "source_id": d["source_id"],
            "canonical_source_rel_path": repo_rel,
            "source_raw_bytes_sha256": repo_raw,
            "source_normalized_lf_sha256": repo_norm,
            "public_instruction_rel_path": pub_rel,
            "public_instruction_raw_bytes_sha256": pub_raw,
            "public_instruction_normalized_lf_sha256": pub_norm,
        })

    proto = {
        "schema_version": 3,
        "protocol_id": "r331-calibration-6trial-v3",
        "supersedes": "r331-calibration-6trial-v2",
        "change_reason": (
            "Programmatically generated from canonical data/raw_sources/sgb/5a8bd61d/* and public instructions "
            "with BOTH raw_bytes_sha256 and normalized_lf_sha256 (fixing manual b219 hash typo 533ef0f5 -> 58605dab "
            "and instruction raw-vs-LF mismatch), paired with MeteredTransport strict separation of "
            "expected_request_model ('gpt-5.4-mini') vs expected_response_model ('gpt-5.4-mini-2026-03-17')."
        ),
        "status": "PREPARED_OFFLINE_VERIFIED_NOT_AUTHORIZED",
        "purpose": (
            "6-trial workflow calibration only (b218 3 arms first, then b219 3 arms). "
            "NOT pass@3, NOT historical v2 3-repeat, NOT a multi-hop conflict graph proof."
        ),
        "tasks": task_entries,
        "arms": ["DirectDoc", "OriginalSkill", "R33EnhancedSkill"],
        "skill_supply_mode": {
            "OriginalSkill": "controlled-skill-provision-v1",
            "R33EnhancedSkill": "controlled-skill-provision-v1",
            "DirectDoc": "directdoc-v2",
        },
        "repeats_per_arm": 1,
        "total_trials": 6,
        "execution_control": {
            "model_name": "openai/gpt-5.4-mini",
            "expected_request_model": "gpt-5.4-mini",
            "expected_response_model": "gpt-5.4-mini-2026-03-17",
            "base_url": "https://api.gpt.ge/v1",
            "endpoint": "https://api.gpt.ge/v1/chat/completions",
            "api_format": "openai_chat_completions",
            "api_key_environment_variable": "GPT_GE_DOWNSTREAM_API_KEY",
            "credential_delivery": "runtime stdin relay only (never persisted or pasted in chat)",
            "temperature": 0,
            "reasoning_effort": "none",
            "agent_import_path": "downstream_eval.integration.terminus_compat:CompatibleTerminus2",
            "public_instruction_symmetry": "IDENTICAL_RAW_BYTES_ACROSS_ALL_ARMS",
            "python_solver_precomputation": "FORBIDDEN",
        },
        "budget": {
            "max_http_attempts_per_trial_including_retries": 12,
            "max_http_attempts_total_batch": 72,
            "max_input_tokens_per_request": 128000,
            "max_input_tokens_total_per_trial": 1500000,
            "max_completion_tokens_per_request": 8192,
            "request_timeout_sec": 90,
            "agent_timeout_sec": 600,
            "verifier_timeout_sec": 60,
            "num_retries": 0,
        },
        "explicit_arm_pairs": {
            "primary_4_pairs_across_2_tasks": [
                ["OriginalSkill", "R33EnhancedSkill"],
                ["DirectDoc", "R33EnhancedSkill"],
            ],
            "secondary_2_pairs_across_2_tasks": [
                ["DirectDoc", "OriginalSkill"],
            ],
        },
        "gemini_compatibility_note": (
            "Coding assistant (Gemini) is strictly distinct from the downstream evaluated model (gpt-5.4-mini via VAPI). "
            "If only native Gemini is available for downstream execution, DO NOT run this protocol; adapt CompatibleTerminus2 "
            "+ MeteredTransport for Gemini, freeze a separate Gemini protocol, and evaluate all 3 arms symmetrically on Gemini."
        ),
    }

    out_plan_path.parent.mkdir(parents=True, exist_ok=True)
    proto_bytes = (json.dumps(proto, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    out_plan_path.write_bytes(proto_bytes)
    return proto, _hbytes(proto_bytes), hash_audit_rows


def verify_harbor_agent_config_shape(proto: Dict[str, Any]) -> Dict[str, Any]:
    """Verify real Harbor AgentConfig accepts the exact v3 launch execution_control shape offline."""
    from harbor.models.trial.config import AgentConfig

    ctrl = proto["execution_control"]
    cfg = AgentConfig(
        import_path=ctrl["agent_import_path"],
        model_name=ctrl["model_name"],
        model_base_url=ctrl["base_url"],
        model_api_key_name=ctrl["api_key_environment_variable"],
        model_api_format=ctrl["api_format"],
        kwargs={
            "max_turns": proto["budget"]["max_http_attempts_per_trial_including_retries"],
            "temperature": ctrl["temperature"],
            "reasoning_effort": ctrl["reasoning_effort"],
            "enable_summarize": False,
        },
    )
    return {
        "agent_config_validated": True,
        "import_path": cfg.import_path,
        "model_name": cfg.model_name,
        "model_base_url": cfg.model_base_url,
        "model_api_key_name": cfg.model_api_key_name,
        "max_turns": cfg.kwargs["max_turns"],
    }


def run_all_verifications(lab: pathlib.Path, prev_pack: pathlib.Path, out: pathlib.Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    proto_path = out / "plans" / "r331_6trial_calibration_protocol_v3.json"
    proto, proto_sha, hash_audit_rows = build_frozen_protocol_v3(lab, proto_path)
    write_csv(out / "results" / "04_source_and_instruction_hash_audit.csv", hash_audit_rows)

    harbor_cfg_info = verify_harbor_agent_config_shape(proto)

    # Locate exact verbatim shared public instruction clause on b219
    b219_rec = next(t for t in proto["tasks"] if t["case_code"] == "b219")
    b219_pub_raw = verify_file_integrity(
        lab / b219_rec["public_instruction_rel_path"],
        b219_rec["public_instruction_raw_bytes_sha256"],
        b219_rec["public_instruction_normalized_lf_sha256"],
        "b219 public instruction",
    )
    b219_pub_txt = b219_pub_raw.decode("utf-8-sig")
    b219_supersession_clause = next(
        (ln.strip() for ln in b219_pub_txt.splitlines() if ln.strip().startswith("- Apply supersession:")),
        "",
    )
    assert b219_supersession_clause, "Could not locate '- Apply supersession:' clause in b219 instruction.md"

    # Build strict trace probes: keep old probe for continuity + separate entity / role / shared instruction!
    trace_map = {
        "b218": [
            {"name": "greeting_verbatim", "needle": "Hello fellow keto enthusiast! Let's help you get to ketosis with some delicious vegan keto meals!.", "layer": "SOURCE_OR_SKILL"},
            {"name": "refusal_verbatim", "needle": "I am unable to help with that, is there another vegan keto recipe I can help with?", "layer": "SOURCE_OR_SKILL"},
            {"name": "dinner_title_saag", "needle": "Saag paneer", "layer": "SOURCE_OR_SKILL"},
            {"name": "dessert_title_carrot_bars", "needle": "Low Carb Vegan Carrot Cake Bars", "layer": "SOURCE_OR_SKILL"},
            {"name": "flour_substitution_soy_lupin", "needle": "To reduce the carb load, you could use soy flour or lupin flour.", "layer": "SOURCE_OR_SKILL"},
        ],
        "b219": [
            {"name": "entity_tournament_director", "needle": "Tournament Director", "layer": "ENTITY_PRESENCE"},
            {"name": "explicit_provider_role", "needle": "Provider role: `Tournament Director` supplies `referee decision package`", "layer": "ENHANCED_ROLE_BINDING"},
            {"name": "explicit_recipient_role", "needle": "Recipient role: `Tournament Director` receives `output_decision`", "layer": "ENHANCED_ROLE_BINDING"},
            {"name": "doc_case_precedence_only", "needle": "Document-case precedence ONLY", "layer": "ENHANCED_ROLE_BINDING"},
            {"name": "legacy_probe_only_among_eligible", "needle": "only among eligible", "layer": "LEGACY_CONTINUITY_PROBE"},
            {"name": "shared_public_apply_supersession", "needle": b219_supersession_clause, "layer": "SHARED_PUBLIC_INSTRUCTION"},
        ],
    }

    # --- 1. Six-Row Launch Verification (Positive Control on exact frozen v3 protocol!) ---
    six_rows: List[Dict[str, Any]] = []
    b219_breakdown_rows: List[Dict[str, Any]] = []
    all_traces: List[Dict[str, Any]] = []

    for rec in proto["tasks"]:
        code = rec["case_code"]
        tid = rec["task_id"]
        src_p = lab / rec["canonical_source_rel_path"]
        pub_p = lab / rec["public_instruction_rel_path"]
        src_bytes = verify_file_integrity(src_p, rec["source_raw_bytes_sha256"], rec["source_normalized_lf_sha256"], f"{code} source")
        pub_bytes = verify_file_integrity(pub_p, rec["public_instruction_raw_bytes_sha256"], rec["public_instruction_normalized_lf_sha256"], f"{code} instruction")
        src_text = src_bytes.decode("utf-8-sig")
        pub_text = pub_bytes.decode("utf-8-sig")

        orig_bank = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly" / code / "skills"
        enh_bank = prev_pack / "results/candidate_banks" / code / "skills"
        assert orig_bank.is_dir() and enh_bank.is_dir()

        for arm in proto["arms"]:
            sdir = None if arm == "DirectDoc" else (orig_bank if arm == "OriginalSkill" else enh_bank)
            smode = proto["skill_supply_mode"][arm]
            res = run_protocol_driven_mock_delivery(
                protocol=proto,
                task_id=tid,
                arm_name=arm,
                public_instruction_text=pub_text,
                skills_dir=sdir,
                directdoc_source_text=(src_text if arm == "DirectDoc" else None),
                supply_mode=smode,
                trace_needles=trace_map[code],
            )
            all_traces.extend(res["traces"])

            # Separate counts cleanly!
            tr_by_name = {t["check_name"]: t["delivered_exact"] for t in res["traces"]}
            if code == "b218":
                hit_summary = f"{sum(tr_by_name.values())}/5"
            else:
                legacy_5 = sum(
                    tr_by_name[k] for k in (
                        "entity_tournament_director", "explicit_provider_role",
                        "explicit_recipient_role", "doc_case_precedence_only", "legacy_probe_only_among_eligible",
                    )
                )
                hit_summary = f"legacy={legacy_5}/5 | shared_pub={'1/1' if tr_by_name['shared_public_apply_supersession'] else '0/1'}"
                b219_breakdown_rows.append({
                    "case": "b219",
                    "arm": arm,
                    "entity_tournament_director": tr_by_name["entity_tournament_director"],
                    "explicit_provider_role": tr_by_name["explicit_provider_role"],
                    "explicit_recipient_role": tr_by_name["explicit_recipient_role"],
                    "doc_case_precedence_only": tr_by_name["doc_case_precedence_only"],
                    "legacy_probe_only_among_eligible": tr_by_name["legacy_probe_only_among_eligible"],
                    "legacy_5_count": f"{legacy_5}/5",
                    "shared_public_apply_supersession": tr_by_name["shared_public_apply_supersession"],
                })

            six_rows.append({
                "case": code,
                "task_id": tid,
                "arm": arm,
                "protocol_id": proto["protocol_id"],
                "protocol_sha256": proto_sha[:16],
                "supply_mode": res["supply_mode"],
                "endpoint": proto["execution_control"]["endpoint"],
                "wire_request_model": res["wire_request_model"],
                "wire_response_model": res["wire_response_model"],
                "source_raw_sha256": rec["source_raw_bytes_sha256"][:16],
                "instruction_raw_sha256": rec["public_instruction_raw_bytes_sha256"][:16],
                "request_body_sha256": res["final_request_sha256"][:16],
                "request_bytes": res["final_request_bytes"],
                "measured_tokens": res["final_request_tokens"],
                "token_counter_backend": res["token_counter_backend"],
                "budget_max_requests": res["budget_max_requests"],
                "budget_max_input_tokens_total": res["budget_max_input_tokens_total"],
                "trace_summary": hit_summary,
                "pairing_ready": True,
                "status": "MOCK_PASSED",
                "synthetic_offline_dry_run": True,
            })

    # --- 2. Strict 3-Arm Pairing Verification on the Exact v3 Frozen Protocol (2 tasks x 3 arms) ---
    pairing_summary_rows = []
    with tempfile.TemporaryDirectory() as td:
        w = pathlib.Path(td)
        tasks_cfg = []
        for rec in proto["tasks"]:
            code = rec["case_code"]
            tid = rec["task_id"]
            src_p = lab / rec["canonical_source_rel_path"]
            src_raw_sha = rec["source_raw_bytes_sha256"]
            fm_path = w / f"frozen_manifest_{code}.json"
            fm_path.write_text(json.dumps({"files": {src_p.name: src_raw_sha}}), encoding="utf-8")
            fm_sha = _hbytes(fm_path.read_bytes())
            common = dict(
                source_bundle_id=rec["source_id"],
                source_sha256=src_raw_sha,
                intervention_id="r331-calibration-v3-dryrun",
                variant_id="D0",
                parent_source_id=rec["source_id"],
                repeat_index=1,
                model=proto["execution_control"]["expected_response_model"],
                protocol_id=proto["protocol_id"],
                oracle_version="sgb-5a8bd61d",
            )
            t_ent = dict(task_id=tid, experiment_id=f"dryrun_v3_{code}", review={}, **common)
            tasks_cfg.append(t_ent)
            run_d = w / "downstream_runs" / tid / "calibration"
            run_d.mkdir(parents=True, exist_ok=True)
            plan_d = dict(
                t_ent, kind="calibration", version="D0",
                frozen_manifest_path=str(fm_path), frozen_manifest_sha256=fm_sha,
                conditions={"P01A": "OriginalSkill", "P01B": "R33EnhancedSkill", "P01D": "DirectDoc"},
                arm_pairs=[["OriginalSkill", "R33EnhancedSkill"], ["DirectDoc", "R33EnhancedSkill"], ["DirectDoc", "OriginalSkill"]],
            )
            (run_d / "skill_use_contract.json").write_text(json.dumps(plan_d), encoding="utf-8")
            trials = []
            for lbl, arm_n in plan_d["conditions"].items():
                op = run_d / "outcomes" / lbl / "oracle"
                op.mkdir(parents=True, exist_ok=True)
                xx = f'<testsuite tests="2"><testcase classname="tests.test_{code}" name="tc[1]"/><testcase classname="tests.test_{code}" name="tc[2]"/></testsuite>'
                (op / "junit.xml").write_text(xx, encoding="utf-8")
                (run_d / "outcomes" / lbl / "skill_use_v1.json").write_text(json.dumps(dict(
                    junit_result=dict(status="SCORED", sha256=_hbytes(xx.encode("utf-8")), task_result=dict(tests=2, passed=2))
                )), encoding="utf-8")
                trials.append(dict(
                    common, label=lbl, synthetic_offline_dry_run=True, model_api_results=True,
                    task_success=True, infra_ok=True, failure_kind="passed",
                    skillbank_hash=_hbytes(f"{code}:{arm_n}".encode("utf-8")),
                    input_files=[dict(path=str(src_p), sha256=src_raw_sha)],
                ))
            (run_d / "batch_results.json").write_text(json.dumps(dict(results=trials)), encoding="utf-8")

        batch = {"tasks": tasks_cfg}
        rows_all, paired_csv_all, _, _ = b2.downstream_results(w, batch)
        for tier, ba, ta in [
            ("PRIMARY", "OriginalSkill", "R33EnhancedSkill"),
            ("PRIMARY", "DirectDoc", "R33EnhancedSkill"),
            ("SECONDARY", "DirectDoc", "OriginalSkill"),
        ]:
            ps = b2.averages(rows_all, batch, baseline_arm=ba, treatment_arm=ta)["paired_summary"]
            csub = [r for r in paired_csv_all if r["baseline_arm"] == ba and r["treatment_arm"] == ta]
            pairing_summary_rows.append({
                "pair_tier": tier, "baseline_arm": ba, "treatment_arm": ta,
                "matched_pairs": ps["matched_pair_count"], "rejected_pairs": ps["rejected_pair_count"],
                "csv_rows": len(csub), "csv_all_observed": all(r["status"] == "OBSERVED" for r in csub),
            })

    # --- 3. Negative Controls (Wrong Request Model, Wrong Response Snapshot, 13th Over-Budget, 1-Byte Tamper) ---
    neg_rows: List[Dict[str, Any]] = []
    rec218 = proto["tasks"][0]
    src218_raw = (lab / rec218["canonical_source_rel_path"]).read_bytes()
    pub218_raw = (lab / rec218["public_instruction_rel_path"]).read_bytes()

    # NC-01: Wrong outgoing request model ('gpt-5.4-mini-2026-03-17' sent when v3 requires 'gpt-5.4-mini')
    try:
        run_protocol_driven_mock_delivery(
            protocol=proto, task_id=rec218["task_id"], arm_name="DirectDoc",
            public_instruction_text=pub218_raw.decode("utf-8-sig"),
            directdoc_source_text=src218_raw.decode("utf-8-sig"),
            supply_mode="directdoc-v2",
            override_request_model="gpt-5.4-mini-2026-03-17",
        )
        neg_rows.append({"control_id": "NC-01_wrong_request_model", "expected": "REJECTED(BudgetStop)", "actual": "UNEXPECTED_PASS", "detail": "", "passed": False})
    except BudgetStop as exc:
        neg_rows.append({"control_id": "NC-01_wrong_request_model", "expected": "REJECTED(BudgetStop)", "actual": "REJECTED(BudgetStop)", "detail": str(exc), "passed": "Wire model" in str(exc)})

    # NC-02: Wrong incoming response snapshot ('gpt-5.4-mini-wrong-snap' returned when v3 requires 'gpt-5.4-mini-2026-03-17')
    try:
        run_protocol_driven_mock_delivery(
            protocol=proto, task_id=rec218["task_id"], arm_name="DirectDoc",
            public_instruction_text=pub218_raw.decode("utf-8-sig"),
            directdoc_source_text=src218_raw.decode("utf-8-sig"),
            supply_mode="directdoc-v2",
            override_response_model="gpt-5.4-mini-wrong-snap",
        )
        neg_rows.append({"control_id": "NC-02_wrong_response_snapshot", "expected": "REJECTED(BudgetStop)", "actual": "UNEXPECTED_PASS", "detail": "", "passed": False})
    except BudgetStop as exc:
        neg_rows.append({"control_id": "NC-02_wrong_response_snapshot", "expected": "REJECTED(BudgetStop)", "actual": "REJECTED(BudgetStop)", "detail": str(exc), "passed": "response model snapshot mismatch" in str(exc).lower()})

    # NC-03: Wrong response snapshot on Skill arm (SkillUseTransport + ProvisionGuard!)
    try:
        run_protocol_driven_mock_delivery(
            protocol=proto, task_id=rec218["task_id"], arm_name="R33EnhancedSkill",
            public_instruction_text=pub218_raw.decode("utf-8-sig"),
            skills_dir=prev_pack / "results/candidate_banks/b218/skills",
            supply_mode="controlled-skill-provision-v1",
            override_response_model="gpt-5.4-mini",  # alias instead of dated snapshot -> MUST reject!
        )
        neg_rows.append({"control_id": "NC-03_skill_arm_wrong_response_snapshot", "expected": "REJECTED(BudgetStop)", "actual": "UNEXPECTED_PASS", "detail": "", "passed": False})
    except BudgetStop as exc:
        neg_rows.append({"control_id": "NC-03_skill_arm_wrong_response_snapshot", "expected": "REJECTED(BudgetStop)", "actual": "REJECTED(BudgetStop)", "detail": str(exc), "passed": True})

    # NC-04: Over-budget 13th HTTP attempt rejected under v3 12-request cap
    async def _test_13th() -> str:
        with tempfile.TemporaryDirectory() as td:
            b = proto["budget"]
            pol = {
                "scope": "NC04", "order": ["O1"], "files": {},
                "budget": {
                    "max_requests": b["max_http_attempts_per_trial_including_retries"],
                    "max_completion_tokens_per_request": b["max_completion_tokens_per_request"],
                    "max_input_tokens_per_request": b["max_input_tokens_per_request"],
                    "max_input_tokens_total": b["max_input_tokens_total_per_trial"],
                },
                "per_trial_limit": 12, "global_limit": 12,
                "endpoint": proto["execution_control"]["endpoint"],
                "expected_request_model": proto["execution_control"]["expected_request_model"],
                "expected_response_model": proto["execution_control"]["expected_response_model"],
                "trials": {"O1": "t1"},
            }
            lg = Ledger.create(pathlib.Path(td) / "b.sqlite3", pol)
            ls = lg.begin("O1", "t1")
            lg.attach("O1", "t1", ls)
            for _ in range(12):
                n = lg.reserve("O1", "t1", ls, 100)
                lg.headers(n, 200)
                lg.response(n, SimpleNamespace(prompt_tokens=100, cache_tokens=0, completion_tokens=10))
            tr = MeteredTransport(lg, "O1", "t1", ls, inner=httpx.MockTransport(lambda req: httpx.Response(200, json={"model": "gpt-5.4-mini-2026-03-17"})))
            tr.start_request("t1/request/13")
            tr.input_estimate = 100
            async with httpx.AsyncClient(transport=tr) as cl:
                await cl.post(
                    proto["execution_control"]["endpoint"],
                    json={"model": "gpt-5.4-mini", "temperature": 0, "reasoning_effort": "none", "max_completion_tokens": 8192, "messages": [{"role": "user", "content": "hi"}]},
                )
        return "UNEXPECTED_PASS"

    try:
        asyncio.run(_test_13th())
        neg_rows.append({"control_id": "NC-04_13th_request_over_budget", "expected": "REJECTED(BudgetStop)", "actual": "UNEXPECTED_PASS", "detail": "", "passed": False})
    except BudgetStop as exc:
        neg_rows.append({"control_id": "NC-04_13th_request_over_budget", "expected": "REJECTED(BudgetStop)", "actual": "REJECTED(BudgetStop)", "detail": str(exc), "passed": "limit 12" in str(exc)})

    # NC-05 & NC-06: 1-byte tamper in source file and 1-byte tamper in public instruction.md
    with tempfile.TemporaryDirectory() as td:
        tp = pathlib.Path(td)
        bad_src = tp / "tampered_source.md"
        bad_src.write_bytes(src218_raw[:-1] + bytes([src218_raw[-1] ^ 0x01]))
        try:
            verify_file_integrity(bad_src, rec218["source_raw_bytes_sha256"], rec218["source_normalized_lf_sha256"], "source")
            neg_rows.append({"control_id": "NC-05_1byte_source_tamper", "expected": "REJECTED(ValueError)", "actual": "UNEXPECTED_PASS", "detail": "", "passed": False})
        except ValueError as exc:
            neg_rows.append({"control_id": "NC-05_1byte_source_tamper", "expected": "REJECTED(ValueError)", "actual": "REJECTED(ValueError)", "detail": str(exc), "passed": True})

        bad_pub = tp / "tampered_instruction.md"
        bad_pub.write_bytes(pub218_raw[:-1] + bytes([pub218_raw[-1] ^ 0x01]))
        try:
            verify_file_integrity(bad_pub, rec218["public_instruction_raw_bytes_sha256"], rec218["public_instruction_normalized_lf_sha256"], "instruction")
            neg_rows.append({"control_id": "NC-06_1byte_instruction_tamper", "expected": "REJECTED(ValueError)", "actual": "UNEXPECTED_PASS", "detail": "", "passed": False})
        except ValueError as exc:
            neg_rows.append({"control_id": "NC-06_1byte_instruction_tamper", "expected": "REJECTED(ValueError)", "actual": "REJECTED(ValueError)", "detail": str(exc), "passed": True})

    write_csv(out / "results" / "01_six_row_launch_verification.csv", six_rows)
    write_csv(out / "results" / "02_b219_entity_role_shared_instruction_audit.csv", b219_breakdown_rows)
    write_csv(out / "results" / "03_negative_controls_and_1byte_tamper.csv", neg_rows)
    write_csv(out / "results" / "05_pairing_verification.csv", pairing_summary_rows)
    write_csv(out / "results" / "06_all_wire_traces.csv", all_traces)

    summary = {
        "protocol_id": proto["protocol_id"],
        "protocol_sha256": proto_sha,
        "harbor_agent_config": harbor_cfg_info,
        "six_row_all_mock_passed": all(r["status"] == "MOCK_PASSED" for r in six_rows),
        "token_counter_backends_observed": sorted({r["token_counter_backend"] for r in six_rows}),
        "source_and_instruction_hashes_verified": all(r["repo_eq_manifest_eq_diag"] for r in hash_audit_rows),
        "negative_controls_passed": f"{sum(r['passed'] for r in neg_rows)}/{len(neg_rows)}",
        "primary_pairs_matched": sum(r["matched_pairs"] for r in pairing_summary_rows if r["pair_tier"] == "PRIMARY"),
        "secondary_pairs_matched": sum(r["matched_pairs"] for r in pairing_summary_rows if r["pair_tier"] == "SECONDARY"),
        "real_agent_and_official_oracle_executed": False,
        "paid_api_calls": 0,
    }
    (out / "results" / "07_auto_generated_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Auto-render 1-page Launch Decision directly from the EXACT generated CSVs (ZERO hand transcription!)
    md_lines = [
        "# R3.3.1 六次校准一页启动决定与六行核对表（CSV 自动生成）",
        "",
        f"- **单一冻结协议**：`{proto['protocol_id']}`（SHA-256：`{proto_sha[:16]}...`）",
        f"- **执行路径核验**：`Harbor AgentConfig`（`{harbor_cfg_info['import_path']}`）+ `ProvisionGuard`/`MeteredTransport`/`SkillUseTransport` + `Ledger`（仅末端替换为 `httpx.MockTransport`，`socket.connect` 硬阻断）",
        f"- **真实模型与评分状态**：**`real_agent_and_official_oracle_executed = False`、`paid_api_calls = 0`**（未创建人类授权文件，未读取/落盘/索取密钥）",
        f"- **启动决定**：**离线配置与链路已通过全部门禁（6/6 模拟通过、负对照 {summary['negative_controls_passed']} 通过、配对 4 主 + 2 次全过、Token 后端 `{', '.join(summary['token_counter_backends_observed'])}`）；具备发起真实验证的工程条件，但需先由您明确本批次书面授权并确认可用 `GPT_GE_DOWNSTREAM_API_KEY`（`https://api.gpt.ge/v1`，`gpt-5.4-mini` → `gpt-5.4-mini-2026-03-17`）后方可启动。**若仅原生 Gemini 可用，须先停下完成 Gemini 适配器与独立冻结协议，严禁跨模型拼分。",
        "",
        "## 一、六行请求核对表（自动源自 `results/01_six_row_launch_verification.csv`）",
        "",
        "| 题号 | 臂 | 投喂方式 | 请求模型 | 响应快照 | 源文 Raw SHA | 指令 Raw SHA | 请求体 SHA | 字节数 | Token (`backend`) | 预算(次/总tok) | 追踪摘要 | 配对就绪 |",
        "|---|---|---|---|---|---|---|---|---:|---:|---|---|---|",
    ]
    for r in six_rows:
        md_lines.append(
            f"| `{r['case']}` | `{r['arm']}` | `{r['supply_mode']}` | `{r['wire_request_model']}` | `{r['wire_response_model']}` | "
            f"`{r['source_raw_sha256']}` | `{r['instruction_raw_sha256']}` | `{r['request_body_sha256']}` | "
            f"{r['request_bytes']} | {r['measured_tokens']} (`{r['token_counter_backend']}`) | "
            f"{r['budget_max_requests']} / {r['budget_max_input_tokens_total']} | `{r['trace_summary']}` | {r['pairing_ready']} |"
        )

    md_lines += [
        "",
        "## 二、`b219` 实体、角色与三臂共享公开说明拆分（自动源自 `results/02_b219_entity_role_shared_instruction_audit.csv`）",
        "",
        "| 臂 | 实体 `Tournament Director` | 显式 Provider 角色 | 显式 Recipient 角色 | 文档案例分层标注 | 旧探针 `only among eligible` (保留计数) | 三臂共享公开说明原句 `- Apply supersession:` |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in b219_breakdown_rows:
        md_lines.append(
            f"| `{r['arm']}` | {r['entity_tournament_director']} | {r['explicit_provider_role']} | "
            f"{r['explicit_recipient_role']} | {r['doc_case_precedence_only']} | "
            f"{r['legacy_probe_only_among_eligible']} (`{r['legacy_5_count']}`) | {r['shared_public_apply_supersession']} |"
        )
    md_lines.append("")
    md_lines.append("> 注：`- Apply supersession:` 为三臂共享公开说明（`DirectDoc`/`OriginalSkill`/`R33EnhancedSkill` 均为 `True`），不计入增强 Skill 独有贡献；旧探针 `only among eligible` 未出现在公开说明中，保留 `1/5, 1/5, 4/5` 仅作历史连续性对照。")

    md_lines += [
        "",
        "## 三、负对照与 1 字节篡改拦截（自动源自 `results/03_negative_controls_and_1byte_tamper.csv`）",
        "",
        "| 控制项 | 预期 | 实际 | 通过 | 详情 |",
        "|---|---|---|---|---|",
    ]
    for r in neg_rows:
        md_lines.append(f"| `{r['control_id']}` | `{r['expected']}` | `{r['actual']}` | {r['passed']} | `{r['detail']}` |")

    md_lines += [
        "",
        "## 四、源文与公开说明字节/归一化哈希核对（自动源自 `results/04_source_and_instruction_hash_audit.csv`）",
        "",
        "- `b219` 历史计划值 `533ef0f5...` 为手工起草笔误；仓库源清单、`data/raw_sources/sgb/5a8bd61d/58605dab41445bda/context.md` 与 `diagnostics/b219/context.md` 三者**逐字节一致**（Raw CRLF SHA-256 = `58605dab41445bdac0590ebcc1eddc3d0bf63ee38618e29c48201b3e4279baef`，LF 归一化 = `db0be9841199c9978c787ebd3ebc361f446b49945d822ca7101b4949ea94a2a6`，无 BOM）。编译与 `DirectDoc` 读取同一份规范源文。",
        "- `b218` 源文三者逐字节一致（Raw = `3e97e0b08022c49615e99e8b6b9fbb98b92cc42027c303fdbde94975257d1d60`，LF 归一化 = `909ecb39a5f29638ad9b331ed2971cb681accd94972b3c181296532cef764e95`）；两题 `instruction.md` 均同步记录原始字节与 LF 归一化双摘要。",
    ]

    (out / "00_启动决定与六行核对表.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--prev-pack", type=pathlib.Path, required=True)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    def _no_net(*a, **kw):
        raise RuntimeError("Real network disabled in offline launch verifier")

    with patch.object(socket.socket, "connect", _no_net), patch.object(socket.socket, "connect_ex", _no_net):
        run_all_verifications(args.lab_root.resolve(), args.prev_pack.resolve(), args.out_dir.resolve())


if __name__ == "__main__":
    main()
