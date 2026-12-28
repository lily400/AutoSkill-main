"""R3.3.1 Pre-Trial Final Offline Check (Sections 1, 2, 3).

Zero network calls, zero paid API calls, zero writes to formal/frozen directories.
Executes:
  1. b218 knowledge coverage audit (required vs source candidates vs generated vs delivered across all 3 arms).
  2. b219 process_rule negative controls, exact raw-span/line/digest provenance audit, and dual entity-vs-role audit.
  3. 6-trial protocol-driven offline dry-run (b218, b219 x DirectDoc, OriginalSkill, R33EnhancedSkill)
     reading plans/r331_6trial_calibration_protocol_v1.json (max_requests=12, max_input_tokens_total=1,500,000),
     using real production ProvisionGuard/SkillUseTransport/MeteredTransport + autonomous-selection omission audit
     + full producer -> frozen manifest -> downstream_results -> CSV -> explicit 3-arm pairing (4 primary + 2 secondary).
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List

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
from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33
from prototype_m1m2m3_r3_3_1.skillbank_bridge import (
    _extract_source_only_items,
    audit_bank_entity_and_role_coverage,
    compile_r331_skillbank_candidate,
    run_protocol_driven_mock_delivery,
)


def _h(s: str) -> str:
    return sha256(s.encode("utf-8")).hexdigest()


def write_csv(path: pathlib.Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--protocol-json", type=pathlib.Path, required=True)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    protocol = json.loads(args.protocol_json.read_text(encoding="utf-8-sig"))
    assert protocol["budget"]["max_http_attempts_per_trial_including_retries"] == 12
    assert protocol["budget"]["max_input_tokens_total_per_trial"] == 1500000

    # Load frozen source docs & public instructions read-only
    assets = {
        "b218": {
            "task_id": "recipe_rewrite_validator_001",
            "source_id": "sgb-82da0ed76c733c89",
            "source_path": lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics/b218/context.md",
            "pub_ins_path": lab / "runs/eval/sgb/B2_V2_Pilot_4Arm_20261225_r2/workspace/tasks/public/recipe_rewrite_validator_001/instruction.md",
            "orig_bank": lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly/b218/skills",
        },
        "b219": {
            "task_id": "center_authority_lift_adjudicator_001",
            "source_id": "sgb-0f0289ffbe765e5b",
            "source_path": lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics/b219/context.md",
            "pub_ins_path": lab / "runs/eval/sgb/B2_V2_RS_b219_20261227/workspace/tasks/public/center_authority_lift_adjudicator_001/instruction.md",
            "orig_bank": lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly/b219/skills",
        },
    }

    builds: Dict[str, Any] = {}
    sources: Dict[str, str] = {}
    pub_ins: Dict[str, str] = {}
    for code, cfg in assets.items():
        sources[code] = cfg["source_path"].read_text(encoding="utf-8-sig")
        pub_ins[code] = cfg["pub_ins_path"].read_text(encoding="utf-8-sig")
        builds[code] = compile_r331_skillbank_candidate(
            source_text=sources[code],
            original_bank_dir=cfg["orig_bank"],
            out_candidate_dir=out / "candidate_banks" / code,
            source_id=cfg["source_id"],
            skill_id=f"r331-verified-rules-{code}",
            block_on_conflict=True,
        )
        assert not builds[code].blocked_due_to_conflict

    # ==========================================================================
    # SECTION 1: b218 Knowledge Coverage (Required vs Source Candidates vs Generated vs Delivered)
    # ==========================================================================
    src218 = sources["b218"]
    src218_lines = src218.splitlines()
    # Audit every notable title candidate mentioned in b218 Q1 source
    b218_title_audit_rows = []
    for ln_no, purpose, in_q1_body in [
        (23, "PRIMARY_DINNER_TARGET_TITLE (keyword-matched per public instruction)", True),
        (52, "PRIMARY_DESSERT_BLOG_POST_TITLE (exact-match candidate #1)", True),
        (64, "SIDEBAR_LINK_TEASER (followed by date/category line — non-target)", False),
        (67, "SIDEBAR_LINK_TEASER (followed by date/category line — non-target)", False),
        (70, "SIDEBAR_LINK_TEASER (followed by date/category line — non-target)", False),
        (91, "NOTES_SUBHEADING (notes on making bars — commentary/notes header)", False),
        (98, "VARIANT_DESSERT_SUBHEADING (caption variant before net carbs — multiple-candidate ambiguity)", True),
        (103, "PRIMARY_DESSERT_RECIPE_CARD_TITLE (followed by Print Recipe + Course Dessert + Ingredients — exact-match candidate #2)", True),
        (138, "RELATED_POST_RECOMMENDATION (under Related — non-target)", False),
        (140, "RELATED_POST_RECOMMENDATION (under Related — non-target)", False),
        (142, "RELATED_POST_RECOMMENDATION (under Related — non-target)", False),
        (147, "POST_NAVIGATION_LINK (Previous post — non-target)", False),
        (149, "POST_NAVIGATION_LINK (Next post — non-target)", False),
    ]:
        line_txt = src218_lines[ln_no - 1].strip()
        gen_hit = [i for i in builds["b218"].compiled_items if i.item_kind == "ITEM_TITLE" and i.text == line_txt]
        b218_title_audit_rows.append({
            "source_line": ln_no,
            "raw_line_text": line_txt,
            "source_purpose": purpose,
            "is_primary_body_target_or_variant": in_q1_body,
            "extracted_by_r331": bool(gen_hit),
            "verification_status": gen_hit[0].verification_status if gen_hit else "EXCLUDED_NON_TARGET",
        })
    write_csv(out / "01b_b218_source_title_candidates_audit.csv", b218_title_audit_rows)

    # ==========================================================================
    # SECTION 2: b219 process_rule neg controls + Provenance Audit + Dual Entity/Role Audit
    # ==========================================================================
    proc_rows = []
    for text_in in (
        "Only the Review Coordinator provides the travel permit.",
        "Only the Manager issues the Receipt.",
        "No policy is stated.",
    ):
        ir_p = extract_b_r33(text_in, normalize_soft_wraps=False)
        its_p = _extract_source_only_items(text_in, ir_p)
        proc_rows.append({
            "synthetic_input": text_in,
            "role_rules": sum(i.item_kind == "ROLE_RULE" for i in its_p),
            "process_rules": sum(i.item_kind == "PROCESS_RULE" for i in its_p),
            "all_spans_nonempty": all(i.source_span_end > i.source_span_start for i in its_p),
            "passed": sum(i.item_kind == "PROCESS_RULE" for i in its_p) == 0,
        })
    write_csv(out / "02_b219_process_rule_neg_controls.csv", proc_rows)

    prov_rows = []
    for code in ("b218", "b219"):
        src = sources[code]
        doc_sha = _h(src)
        ix = json.loads((out / "candidate_banks" / code / "provenance_index.json").read_text(encoding="utf-8"))
        assert ix["source_sha256"] == doc_sha
        for it in ix["compiled_items"]:
            a, b = it["source_span_start"], it["source_span_end"]
            raw_sl = src[a:b]
            act_ln = src.count("\n", 0, a) + 1
            prov_rows.append({
                "case": code,
                "item_id": it["item_id"],
                "item_kind": it["item_kind"],
                "evidence_role": it["evidence_role"],
                "verification_status": it["verification_status"],
                "doc_sha256_match": ix["source_sha256"] == doc_sha,
                "declared_line": it["source_line"],
                "actual_line": act_ln,
                "line_match": it["source_line"] == act_ln,
                "span_chars": b - a,
                "nonempty_span": (b - a) > 0,
                "raw_excerpt_sha_match": _h(raw_sl) == it["raw_source_excerpt_sha256"],
                "compiled_text_sha_match": _h(it["text"]) == it["compiled_text_sha256"],
                "raw_excerpt_preview": raw_sl[:120],
                "compiled_preview": it["text"][:120],
            })
    write_csv(out / "02b_provenance_span_and_digest_audit.csv", prov_rows)

    # Dual entity-presence vs explicit-role/rule presence audit on BOTH OriginalSkill and R33EnhancedSkill
    b219_checks = [
        {"name": "entity_and_provider_role", "needle": "Tournament Director", "role_pattern": r"Provider role:\s*`Tournament Director`.*referee decision package"},
        {"name": "entity_and_recipient_role", "needle": "Tournament Director", "role_pattern": r"Recipient role:\s*`Tournament Director`.*output_decision"},
        {"name": "doc_case_precedence_tagged", "needle": "Document-case precedence ONLY", "role_pattern": r"do NOT substitute document example records for runtime objects"},
        {"name": "no_generic_transcript_heading", "needle": "Conversation Transcript", "role_pattern": r"Conversation Transcript"},
    ]
    ent_rows = []
    for arm_lbl, sdir in [
        ("OriginalSkill", assets["b219"]["orig_bank"]),
        ("R33EnhancedSkill", pathlib.Path(builds["b219"].candidate_bank_dir)),
    ]:
        for r in audit_bank_entity_and_role_coverage(sdir, b219_checks):
            ent_rows.append({"case": "b219", "arm": arm_lbl, **r})
    write_csv(out / "02c_b219_entity_vs_role_audit.csv", ent_rows)

    # ==========================================================================
    # SECTION 3: 6-Trial Protocol-Driven Offline Dry-Run + Autonomous Omission Check + 3-Arm Strict Pairing
    # ==========================================================================
    trace_needles_map = {
        "b218": [
            {"name": "greeting_verbatim", "needle": "Hello fellow keto enthusiast! Let's help you get to ketosis with some delicious vegan keto meals!.", "category": "REQUIRED_VERBATIM"},
            {"name": "refusal_verbatim", "needle": "I am unable to help with that, is there another vegan keto recipe I can help with?", "category": "SOURCE_VERBATIM"},
            {"name": "dinner_title_saag", "needle": "Saag paneer", "category": "REQUIRED_KEYWORD_TITLE"},
            {"name": "dessert_title_carrot_bars", "needle": "Low Carb Vegan Carrot Cake Bars", "category": "REQUIRED_EXACT_TITLE"},
            {"name": "flour_substitution_soy_lupin", "needle": "To reduce the carb load, you could use soy flour or lupin flour.", "category": "REQUIRED_FLOUR_SUBSTITUTION"},
        ],
        "b219": [
            {"name": "entity_tournament_director", "needle": "Tournament Director", "category": "REQUIRED_ROLE_ENTITY"},
            {"name": "explicit_provider_role", "needle": "Provider role: `Tournament Director` supplies `referee decision package`", "category": "EXPLICIT_PROVIDER_ROLE"},
            {"name": "explicit_recipient_role", "needle": "Recipient role: `Tournament Director` receives `output_decision`", "category": "EXPLICIT_RECIPIENT_ROLE"},
            {"name": "doc_case_precedence_only", "needle": "Document-case precedence ONLY", "category": "DOCUMENT_CASE_PRECEDENCE"},
            {"name": "public_elig_before_supersede", "needle": "only among eligible", "category": "SHARED_PUBLIC_CONTRACT_RULE"},
        ],
    }

    dryrun_rows = []
    b218_cov_matrix = []
    dryrun_wire_details = []

    for code in ("b218", "b219"):
        cfg = assets[code]
        for arm in ("DirectDoc", "OriginalSkill", "R33EnhancedSkill"):
            res = run_protocol_driven_mock_delivery(
                protocol=protocol,
                task_id=cfg["task_id"],
                arm_name=arm,
                public_instruction_text=pub_ins[code],
                skills_dir=(None if arm == "DirectDoc" else (cfg["orig_bank"] if arm == "OriginalSkill" else pathlib.Path(builds[code].candidate_bank_dir))),
                directdoc_source_text=(sources[code] if arm == "DirectDoc" else None),
                supply_mode=("directdoc-v2" if arm == "DirectDoc" else "controlled-skill-provision-v1"),
                trace_needles=trace_needles_map[code],
            )
            dryrun_rows.append({
                "case": code,
                "task_id": cfg["task_id"],
                "arm": arm,
                "synthetic_offline_dry_run": res["synthetic_offline_dry_run"],
                "supply_mode": res["supply_mode"],
                "protocol_id": res["protocol_id"],
                "budget_max_requests": res["budget_max_requests"],
                "budget_max_input_tokens_total": res["budget_max_input_tokens_total"],
                "public_instruction_sha256": res["public_instruction_sha256"][:16],
                "skillbank_count": res["skillbank_count"],
                "selected_skill_count": res["selected_skill_count"],
                "unselected_skill_count": res["unselected_skill_count"],
                "final_request_bytes": res["final_request_bytes"],
                "final_request_tiktoken_o200k": res["final_request_tiktoken_o200k"],
                "final_request_sha256": res["final_request_sha256"][:16],
                "delivered_exact_count": sum(t["delivered_exact"] for t in res["traces"]),
                "trace_total": len(res["traces"]),
            })
            dryrun_wire_details.extend(res["traces"])

    # Autonomous selection omission dry-run on b218 (symmetric across OriginalSkill & R33EnhancedSkill!)
    for arm, sdir in [("OriginalSkill", assets["b218"]["orig_bank"]), ("R33EnhancedSkill", pathlib.Path(builds["b218"].candidate_bank_dir))]:
        all_ids = sorted(p.relative_to(sdir).parts[0] for p in sdir.rglob("SKILL.md"))
        # Simulate autonomous agent selecting ONLY the first skill and skipping the rest!
        auto_res = run_protocol_driven_mock_delivery(
            protocol=protocol,
            task_id=assets["b218"]["task_id"],
            arm_name=arm,
            public_instruction_text=pub_ins["b218"],
            skills_dir=sdir,
            supply_mode="autonomous-skill-use-v1",
            autonomous_select_ids=all_ids[:1],
            trace_needles=trace_needles_map["b218"],
        )
        dryrun_rows.append({
            "case": "b218_autonomous_omission_demo",
            "task_id": assets["b218"]["task_id"],
            "arm": arm,
            "synthetic_offline_dry_run": True,
            "supply_mode": auto_res["supply_mode"],
            "protocol_id": auto_res["protocol_id"],
            "budget_max_requests": auto_res["budget_max_requests"],
            "budget_max_input_tokens_total": auto_res["budget_max_input_tokens_total"],
            "public_instruction_sha256": auto_res["public_instruction_sha256"][:16],
            "skillbank_count": auto_res["skillbank_count"],
            "selected_skill_count": auto_res["selected_skill_count"],
            "unselected_skill_count": auto_res["unselected_skill_count"],
            "final_request_bytes": auto_res["final_request_bytes"],
            "final_request_tiktoken_o200k": auto_res["final_request_tiktoken_o200k"],
            "final_request_sha256": auto_res["final_request_sha256"][:16],
            "delivered_exact_count": sum(t["delivered_exact"] for t in auto_res["traces"]),
            "trace_total": len(auto_res["traces"]),
        })

    write_csv(out / "03_six_trial_dryrun_delivery.csv", dryrun_rows)
    write_csv(out / "03d_six_trial_wire_traces.csv", dryrun_wire_details)

    # Build clean b218 required vs generated vs delivered-per-arm summary table
    b218_gen_txt = "\n".join(i.text for i in builds["b218"].compiled_items)
    for nd in trace_needles_map["b218"]:
        by_arm = {
            t["arm"]: t["final_request_location"]
            for t in dryrun_wire_details
            if t["task_id"] == assets["b218"]["task_id"] and t["check_name"] == nd["name"] and t["supply_mode"] != "autonomous-skill-use-v1"
        }
        b218_cov_matrix.append({
            "item_name": nd["name"],
            "category": nd["category"],
            "in_source": nd["needle"] in sources["b218"],
            "in_r331_generated_skill": nd["needle"] in b218_gen_txt,
            "delivered_DirectDoc": by_arm.get("DirectDoc", "ABSENT"),
            "delivered_OriginalSkill": by_arm.get("OriginalSkill", "ABSENT"),
            "delivered_R33EnhancedSkill": by_arm.get("R33EnhancedSkill", "ABSENT"),
        })
    write_csv(out / "01_b218_coverage_required_generated_delivered.csv", b218_cov_matrix)

    # Full Producer -> Frozen Manifest -> downstream_results -> CSV -> Explicit 3-Arm Pairing (2 tasks x 3 arms = 6 trials!)
    pairing_table = []
    with tempfile.TemporaryDirectory() as td:
        w = pathlib.Path(td)
        tasks_cfg = []
        for code in ("b218", "b219"):
            cfg = assets[code]
            tid = cfg["task_id"]
            # Hash ACTUAL raw bytes on disk (matching formal digest(epath)!)
            src_sha = sha256(cfg["source_path"].read_bytes()).hexdigest()
            fm_path = w / f"frozen_manifest_{code}.json"
            fm_path.write_text(json.dumps({"files": {cfg["source_path"].name: src_sha}}), encoding="utf-8")
            fm_sha = _h(fm_path.read_text(encoding="utf-8"))

            common = dict(
                source_bundle_id=cfg["source_id"],
                source_sha256=src_sha,
                intervention_id="r331-calibration-dryrun",
                variant_id="D0",
                parent_source_id=cfg["source_id"],
                repeat_index=1,
                model=protocol["execution_control"]["expected_response_model"],
                protocol_id=protocol["protocol_id"],
                oracle_version="sgb-5a8bd61d",
            )
            task_entry = dict(task_id=tid, experiment_id=f"dryrun_{code}", review={}, **common)
            tasks_cfg.append(task_entry)
            run = w / "downstream_runs" / tid / "calibration"
            run.mkdir(parents=True, exist_ok=True)
            plan = dict(
                task_entry,
                kind="calibration",
                version="D0",
                frozen_manifest_path=str(fm_path),
                frozen_manifest_sha256=fm_sha,
                conditions={"P01A": "OriginalSkill", "P01B": "R33EnhancedSkill", "P01D": "DirectDoc"},
                arm_pairs=[
                    ["OriginalSkill", "R33EnhancedSkill"],
                    ["DirectDoc", "R33EnhancedSkill"],
                    ["DirectDoc", "OriginalSkill"],
                ],
            )
            (run / "skill_use_contract.json").write_text(json.dumps(plan), encoding="utf-8")
            trials = []
            for lbl, arm_n in plan["conditions"].items():
                p = run / "outcomes" / lbl
                xx = f'<testsuite tests="2"><testcase classname="tests.test_{code}" name="tc[1]"/><testcase classname="tests.test_{code}" name="tc[2]"/></testsuite>'
                (p / "oracle").mkdir(parents=True)
                (p / "oracle/junit.xml").write_text(xx, encoding="utf-8")
                (p / "skill_use_v1.json").write_text(json.dumps(dict(
                    junit_result=dict(status="SCORED", sha256=_h(xx), task_result=dict(tests=2, passed=2))
                )), encoding="utf-8")
                trials.append(dict(
                    common, label=lbl, synthetic_offline_dry_run=True, model_api_results=True,
                    task_success=True, infra_ok=True, failure_kind="passed",
                    skillbank_hash=_h(f"{code}:{arm_n}"),
                    input_files=[dict(path=str(cfg["source_path"]), sha256=src_sha)],
                ))
            (run / "batch_results.json").write_text(json.dumps(dict(results=trials)), encoding="utf-8")

        batch = {"tasks": tasks_cfg}
        rows_all, paired_csv_all, _, _ = b2.downstream_results(w, batch)
        for pair_kind, base_arm, trt_arm in [
            ("PRIMARY", "OriginalSkill", "R33EnhancedSkill"),
            ("PRIMARY", "DirectDoc", "R33EnhancedSkill"),
            ("SECONDARY", "DirectDoc", "OriginalSkill"),
        ]:
            ps = b2.averages(rows_all, batch, baseline_arm=base_arm, treatment_arm=trt_arm)["paired_summary"]
            csv_sub = [r for r in paired_csv_all if r["baseline_arm"] == base_arm and r["treatment_arm"] == trt_arm]
            pairing_table.append({
                "pair_tier": pair_kind,
                "baseline_arm": base_arm,
                "treatment_arm": trt_arm,
                "matched_pairs_across_2_tasks": ps["matched_pair_count"],
                "rejected_pairs": ps["rejected_pair_count"],
                "csv_case_rows": len(csv_sub),
                "csv_all_observed": all(r["status"] == "OBSERVED" for r in csv_sub),
                "synthetic_dry_run_only": True,
            })
    write_csv(out / "03b_six_trial_3arm_pairing_table.csv", pairing_table)

    # Full 8-scenario report_path strict audit table (replaying check331.py scenarios + portable manifest!)
    rp_rows = []
    for scenario in ("ok", "portable_frozen_manifest_ok", "source_bundle_id", "source_sha256", "intervention_id", "repeat_index", "not_here", "oracle_version"):
        with tempfile.TemporaryDirectory() as td:
            w = pathlib.Path(td)
            run = w / "downstream_runs" / "fixture" / "ab"
            src = w / "input.txt"
            src.write_bytes(b"not real data")
            src_sha = _h("not real data")
            common = dict(
                source_bundle_id="sample", source_sha256=src_sha, intervention_id="demo",
                variant_id="D0", parent_source_id="sample", repeat_index=1,
                model="mock", protocol_id="offline-test", oracle_version="v1",
            )
            task = dict(task_id="fixture", experiment_id="isolated_fixture", review={}, **common)
            plan = dict(task, kind="ab", version="D0", conditions={"P01A": "OriginalSkill", "P01B": "R33EnhancedSkill", "P01D": "DirectDoc"})
            if scenario == "portable_frozen_manifest_ok":
                fm = w / "frozen.json"
                fm.write_text(json.dumps({"files": {"missing-portable.txt": src_sha}}), encoding="utf-8")
                plan["frozen_manifest_path"] = str(fm)
                plan["frozen_manifest_sha256"] = _h(fm.read_text(encoding="utf-8"))
            run.mkdir(parents=True, exist_ok=True)
            (run / "skill_use_contract.json").write_text(json.dumps(plan), encoding="utf-8")
            tr = []
            for lbl in plan["conditions"]:
                p = run / "outcomes" / lbl
                xx = '<testsuite tests="1"><testcase classname="synthetic" name="fixture"/></testsuite>'
                (p / "oracle").mkdir(parents=True)
                (p / "oracle/junit.xml").write_text(xx, encoding="utf-8")
                (p / "skill_use_v1.json").write_text(json.dumps(dict(
                    junit_result=dict(status="SCORED", sha256=_h(xx), task_result=dict(tests=1, passed=1))
                )), encoding="utf-8")
                r = dict(common, label=lbl, synthetic_fixture_only=True, model_api_results=True, task_success=True,
                         infra_ok=True, failure_kind="passed", skillbank_hash=_h(lbl), input_files=[dict(path=str(src), sha256=src_sha)])
                if lbl == "P01B":
                    if scenario == "not_here":
                        r["input_files"][0]["path"] = str(w / "missing.txt")
                    elif scenario == "portable_frozen_manifest_ok":
                        r["input_files"][0]["path"] = str(w / "missing-portable.txt")
                    elif scenario != "ok":
                        r[scenario] = {"repeat_index": 2, "source_sha256": _h("other")}.get(scenario, "other")
                tr.append(r)
            (run / "batch_results.json").write_text(json.dumps(dict(results=tr)), encoding="utf-8")
            batch = {"tasks": [task]}
            rows_r, paired_r, _, _ = b2.downstream_results(w, batch)
            m_oe = b2.averages(rows_r, batch, baseline_arm="OriginalSkill", treatment_arm="R33EnhancedSkill")["paired_summary"]["matched_pair_count"]
            m_de = b2.averages(rows_r, batch, baseline_arm="DirectDoc", treatment_arm="R33EnhancedSkill")["paired_summary"]["matched_pair_count"]
            m_do = b2.averages(rows_r, batch, baseline_arm="DirectDoc", treatment_arm="OriginalSkill")["paired_summary"]["matched_pair_count"]
            exp = 1 if scenario in ("ok", "portable_frozen_manifest_ok") else 0
            rp_rows.append({
                "scenario": scenario,
                "expected_p01b_matched": exp,
                "explicit_original_enhanced": m_oe,
                "explicit_doc_enhanced": m_de,
                "explicit_doc_original": m_do,
                "csv_pair_count": len(paired_r),
                "csv_statuses": "|".join(f"{x['baseline_arm']}->{x['treatment_arm']}:{x['status']}" for x in paired_r),
                "passed": (m_oe == exp and m_de == exp and m_do == 1),
            })
    write_csv(out / "03c_report_path_strict_checks.csv", rp_rows)

    summary = {
        "section1_b218_coverage": {
            "required_items_in_r331_generated": f"{sum(r['in_r331_generated_skill'] for r in b218_cov_matrix)}/{len(b218_cov_matrix)}",
            "delivered_DirectDoc": f"{sum(not r['delivered_DirectDoc'].startswith('ABSENT') for r in b218_cov_matrix)}/{len(b218_cov_matrix)}",
            "delivered_OriginalSkill": f"{sum(not r['delivered_OriginalSkill'].startswith('ABSENT') for r in b218_cov_matrix)}/{len(b218_cov_matrix)}",
            "delivered_R33EnhancedSkill": f"{sum(not r['delivered_R33EnhancedSkill'].startswith('ABSENT') for r in b218_cov_matrix)}/{len(b218_cov_matrix)}",
            "non_target_titles_excluded": all(not r["extracted_by_r331"] for r in b218_title_audit_rows if not r["is_primary_body_target_or_variant"]),
        },
        "section2_b219_provenance_and_boundary": {
            "process_rule_neg_controls_passed": f"{sum(r['passed'] for r in proc_rows)}/{len(proc_rows)}",
            "provenance_all_lines_spans_digests_ok": all(r["doc_sha256_match"] and r["line_match"] and r["nonempty_span"] and r["raw_excerpt_sha_match"] and r["compiled_text_sha_match"] for r in prov_rows),
            "provenance_items_checked": len(prov_rows),
            "generic_transcript_headings_excluded": all(r["item_kind"] != "ITEM_TITLE" or "Conversation Transcript" not in r["compiled_preview"] for r in prov_rows),
        },
        "section3_six_trial_dryrun_and_pairing": {
            "protocol_id": protocol["protocol_id"],
            "budget_max_requests": protocol["budget"]["max_http_attempts_per_trial_including_retries"],
            "budget_max_input_tokens_total": protocol["budget"]["max_input_tokens_total_per_trial"],
            "primary_pairs_matched": sum(r["matched_pairs_across_2_tasks"] for r in pairing_table if r["pair_tier"] == "PRIMARY"),
            "secondary_pairs_matched": sum(r["matched_pairs_across_2_tasks"] for r in pairing_table if r["pair_tier"] == "SECONDARY"),
            "report_path_strict_checks_passed": f"{sum(r['passed'] for r in rp_rows)}/{len(rp_rows)}",
        },
        "real_agent_and_official_oracle_executed": False,
        "paid_api_calls": 0,
    }
    (out / "04_pretrial_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
