"""R3.3.1 Full Offline Verification Runner.

Answers the core question:
  Can R3.3 rules flow from raw source text into the Skill the Agent actually receives over the
  formal request-builder wire protocol, and leave verifiable scoring evidence that pairs strictly
  by same source, same protocol, and same intervention?

Zero network calls, zero paid API calls, zero writes to formal/frozen directories.
Outputs:
  01_contract_v2_probes_and_b219.csv
  01b_contract_v2_unseen_synthetic_domains.csv
  02_strict_pairing_producer_to_csv.csv
  03_skillbank_bridge_delivery_traces.csv
  03b_skillbank_bridge_summary.json
  04_b208_bidirectional_with_and_without_edges.csv
  05_R331_summary.json
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, replace
import hashlib
import json
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Tuple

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

from prototype_m1m2m3_r3_2.suite_builder import build_dev_metamorphic_suite, load_partitioned_41_sources
from prototype_m1m2m3_r3_3 import run_r33 as r33
from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33
from prototype_m1m2m3_r3_3.normalize import preprocess_soft_wraps_general
from prototype_m1m2m3_r3_3.schema import sha256_text
from prototype_m1m2m3_r3_3_1.contract_parser_v2 import parse_public_contract_v2
from prototype_m1m2m3_r3_3_1.skillbank_bridge import (
    compile_r331_skillbank_candidate,
    run_formal_mock_delivery_audit,
)
from prototype_m1m2m3_r3_3_1.solver_v2 import execute_r331_query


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


def _H(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ==============================================================================
# PART 1: Public Contract V2 (b219 probes + CE-08 + 2 Unseen Synthetic Domains)
# ==============================================================================
def run_part1_contract_v2(
    lab: pathlib.Path,
    dk: Dict[str, Dict[str, Any]],
    dev_packages_path: pathlib.Path,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    ir_b219, _, ok, _ = r33._rt(extract_b_r33(dk["b219"]["text"]))
    assert ok
    pc_path = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics/b219/public_instruction.md"
    pc0 = pc_path.read_text(encoding="utf-8-sig")
    samples = json.loads(dev_packages_path.read_text(encoding="utf-8-sig"))
    assert len(samples) == 22

    phrase = "Only packages from the authoritative role are eligible."
    status_phrase = "Ignore packages with non-final statuses"
    assert pc0.count(phrase) == 1

    variants = {
        "original": pc0,
        "unrelated_space_wrap": pc0.replace("Candidate vote packages.", "Candidate vote\npackages."),
        "role_space_wrap": pc0.replace(phrase, phrase.replace("authoritative role", "authoritative\nrole")),
        "role_reworded": pc0.replace(phrase, "A package is eligible only if its source role is the authoritative role."),
        "role_official_issuing": pc0.replace(phrase, "Only packages from the official issuing role are eligible."),
        "role_passive": pc0.replace(phrase, "Only packages issued by the authoritative role are eligible."),
        "status_wrap": pc0.replace(status_phrase, status_phrase.replace("packages with", "packages\nwith")),
        "status_reworded": pc0.replace(status_phrase, "Disregard packages with non-final statuses"),
        "ce08_paraphrased_contract": (
            "## Authoritative Rules\n"
            "- A package is valid only if its source_role matches the official issuing role.\n"
            "- Ignore packages whose status is draft, preliminary, or corrupt.\n"
            "- Apply supersedes only among valid eligible packages; if no valid package exists return None.\n"
        ),
        "simple_join_role_space_wrap": pc0,
        "general_join_role_space_wrap": preprocess_soft_wraps_general(
            pc0.replace(phrase, phrase.replace("authoritative role", "authoritative\nrole"))
        )[0],
        "general_join_status_wrap": preprocess_soft_wraps_general(
            pc0.replace(status_phrase, status_phrase.replace("packages with", "packages\nwith"))
        )[0],
    }

    rows: List[Dict[str, Any]] = []
    for mode, text in variants.items():
        pc_old = r33.parse_public_contract_r33(text)
        pc_new = parse_public_contract_v2(text)
        old_pass = 0
        new_pass = 0
        old_wrong = 0
        new_wrong = 0
        new_fails = []
        for pid, x in samples.items():
            q = {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": x["packages"]}
            ro = r33.execute_r33_query(ir_b219, q, public_contract=pc_old)
            rn = execute_r331_query(ir_b219, q, public_contract_v2=pc_new)
            if ro["status"] == "RESOLVED" and ro.get("source_package_id") == x["target"]:
                old_pass += 1
            elif ro.get("source_package_id") is not None and ro.get("source_package_id") != x["target"]:
                old_wrong += 1
            if rn["status"] == "RESOLVED" and rn.get("source_package_id") == x["target"]:
                new_pass += 1
            else:
                new_fails.append(pid)
                if rn.get("source_package_id") is not None and rn.get("source_package_id") != x["target"]:
                    new_wrong += 1
        rows.append({
            "mode": mode,
            "diagnostic_scope": "PUBLIC_CONTRACT_DIAGNOSTIC_NOT_SOURCE_DEGRADATION",
            "raw_sha256": pc_new.raw_sha256[:16],
            "soft_wraps_joined": pc_new.soft_wraps_joined,
            "v2_exclusivity_status": pc_new.exclusivity_status,
            "v2_excluded_statuses": "|".join(pc_new.excluded_statuses),
            "r33_old_passed": old_pass,
            "r33_old_wrong_nonnull": old_wrong,
            "r331_new_passed": new_pass,
            "r331_new_wrong_nonnull": new_wrong,
            "total": len(samples),
            "r331_failures": "|".join(new_fails),
        })

    # --- Post-freeze synthetic unseen business domains (2 distinct domains & roles!) ---
    unseen: List[Dict[str, Any]] = []

    def _run_syn(cid: str, domain: str, src: str, contract: str, pkgs: List[Dict[str, Any]], exp_st: str, exp_pkg: Any, exp_excl_st: str) -> None:
        ir_s, _, ok_s, _ = r33._rt(extract_b_r33(src))
        assert ok_s
        prov_roles = [c.value for c in ir_s.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider"]
        assert len(prov_roles) >= 1, f"Synthetic fixture {cid} failed to extract provider role!"
        pc_s = parse_public_contract_v2(contract)
        res = execute_r331_query(ir_s, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": pkgs}, public_contract_v2=pc_s)
        passed = (
            res["status"] == exp_st
            and res.get("source_package_id") == exp_pkg
            and pc_s.exclusivity_status == exp_excl_st
        )
        unseen.append({
            "case_id": cid,
            "domain": domain,
            "test_type": "SYNTHETIC_UNSEEN_DOMAIN",
            "expected": f"{exp_st}:{exp_pkg} ({exp_excl_st})",
            "actual": f"{res['status']}:{res.get('source_package_id')} ({pc_s.exclusivity_status})",
            "reason": res.get("reason", ""),
            "soft_wraps_joined": pc_s.soft_wraps_joined,
            "passed": passed,
        })

    # Domain A: Clinical Lab Specimen Release (Pathology Director vs Lab Courier)
    src_lab = "# Lab Rules\nYou receive the Specimen Release from the Pathology Director.\n"
    _run_syn(
        "SYN-MED-01_affirmative_reworded_wrap",
        "Clinical_Lab_Specimen_Release",
        src_lab,
        "- A record is eligible only if its source role is the official\n  issuing role.\n- Disregard records with provisional or revoked statuses.\n",
        [{"package_id": "s1", "source_role": "Lab Courier", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}],
        "RESOLVED", None, "EXCLUSIVITY_CONFIRMED",
    )
    _run_syn(
        "SYN-MED-02_negated_open_role_positive",
        "Clinical_Lab_Specimen_Release",
        src_lab,
        "Records from any valid role are eligible.\n",
        [{"package_id": "s1", "source_role": "Lab Courier", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}],
        "RESOLVED", "s1", "NO_EXCLUSIVITY",
    )
    _run_syn(
        "SYN-MED-03_ambiguous_exclusivity_refuses_silent_accept",
        "Clinical_Lab_Specimen_Release",
        src_lab,
        "Eligibility is restricted to senior source role holders per local charter.\n",
        [{"package_id": "s1", "source_role": "Lab Courier", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}],
        "UNKNOWN", None, "EXCLUSIVITY_UNRESOLVED",
    )
    _run_syn(
        "SYN-MED-04_role_rename_and_status_exclusion",
        "Clinical_Lab_Specimen_Release",
        src_lab.replace("Pathology Director", "Chief Toxicologist"),
        "Only records issued by the authorized issuer are valid.\nOmit records marked provisional or revoked.\nApply supersedes only among eligible records.\n",
        [
            {"package_id": "s1", "source_role": "Chief Toxicologist", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
            {"package_id": "s2", "source_role": "Chief Toxicologist", "status": "provisional", "votes": {"side_left": "PASS", "side_right": "PASS"}, "supersedes": "s1"},
        ],
        "RESOLVED", "s1", "EXCLUSIVITY_CONFIRMED",
    )

    # Domain B: Maritime Port Clearance (Harbor Inspector vs Freight Broker)
    src_port = "# Maritime Rules\nYou receive the Port Clearance from the Harbor Inspector.\n"
    _run_syn(
        "SYN-PORT-01_adjacent_items_and_code_block_not_merged",
        "Maritime_Port_Clearance",
        src_port,
        "# Policy\n- Accept only permits issued by the designated\n  authority.\n- Adjacent item: keep logs.\n```\nnot a rule\n```\n- Reject permits with expired or void statuses unless overridden by treaty.\n- Apply supersedes only among eligible permits.\n",
        [
            {"package_id": "p1", "source_role": "Harbor Inspector", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
            {"package_id": "p2", "source_role": "Freight Broker", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}, "supersedes": "p1"},
            {"package_id": "p3", "source_role": "Harbor Inspector", "status": "expired", "votes": {"side_left": "PASS", "side_right": "PASS"}, "supersedes": "p1"},
        ],
        "RESOLVED", "p1", "EXCLUSIVITY_CONFIRMED",
    )
    _run_syn(
        "SYN-PORT-02_conflicting_exclusivity_marks_unresolved",
        "Maritime_Port_Clearance",
        src_port,
        "Only permits issued by the designated authority are valid.\nPermits from any valid role are eligible.\n",
        [{"package_id": "p1", "source_role": "Freight Broker", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}],
        "UNKNOWN", None, "EXCLUSIVITY_UNRESOLVED",
    )
    _run_syn(
        "SYN-PORT-03_no_exclusivity_rule_allows_broker",
        "Maritime_Port_Clearance",
        src_port,
        "Disregard permits with expired or void statuses.\n",
        [{"package_id": "p1", "source_role": "Freight Broker", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}],
        "RESOLVED", "p1", "NO_EXCLUSIVITY",
    )

    summary = {
        "b219_variants_all_22_of_22": all(r["r331_new_passed"] == 22 for r in rows),
        "b219_variants_count": len(rows),
        "r33_old_failed_variants": sum(r["r33_old_passed"] < 22 for r in rows),
        "r331_new_failed_variants": sum(r["r331_new_passed"] < 22 for r in rows),
        "unseen_synthetic_passed": sum(r["passed"] for r in unseen),
        "unseen_synthetic_total": len(unseen),
    }
    return rows, unseen, summary


# ==============================================================================
# PART 2: Strict Pairing Producer -> downstream_results -> CSV -> averages()
# ==============================================================================
def run_part2_strict_pairing_e2e() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    import results as b2_results
    import review as b2_review
    from downstream_eval.scoring.cohort_stats import TrialIdentity, TrialOutcome, pair_cross_condition_degradation

    rows: List[Dict[str, Any]] = []
    scenarios = [
        ("control_same_input", True),
        ("source_bundle_id_drift", False),
        ("source_sha256_drift", False),
        ("intervention_id_drift", False),
        ("missing_source_sha256", False),
        ("actual_file_hash_conflict", False),
        ("model_mismatch", False),
        ("testcase_set_mismatch", False),
    ]

    for sc, exp_match in scenarios:
        with tempfile.TemporaryDirectory() as td:
            work = pathlib.Path(td)
            src_f = work / "source.md"
            src_f.write_bytes(b"canonical source document bytes")
            src_sha = _H(b"canonical source document bytes")
            run = work / "downstream_runs" / "fixture" / "ab"
            ident = {
                "source_bundle_id": "test_bundle",
                "source_sha256": src_sha,
                "intervention_id": "test_int",
                "model": "test_model",
                "protocol_id": "unified-cal-v1",
            }
            task = {"task_id": "fixture", "experiment_id": "mock_only", "review": {}, **ident}
            plan = dict(task, kind="ab", version="D0", conditions={"P01A": "OriginalSkill", "P01B": "ImprovedSkill"})
            run.mkdir(parents=True, exist_ok=True)
            (run / "skill_use_contract.json").write_text(json.dumps(plan), encoding="utf-8")

            trials = []
            for idx_l, lbl in enumerate(("P01A", "P01B")):
                op = run / "outcomes" / lbl / "oracle"
                op.mkdir(parents=True, exist_ok=True)
                tc_name = "other_case" if (sc == "testcase_set_mismatch" and idx_l == 1) else "only_case"
                xml_b = f'<testsuite name="syn" tests="1"><testcase classname="demo" name="{tc_name}"/></testsuite>'.encode()
                (op / "junit.xml").write_bytes(xml_b)
                (run / "outcomes" / lbl / "skill_use_v1.json").write_text(json.dumps({
                    "junit_result": {"status": "SCORED", "sha256": _H(xml_b), "task_result": {"tests": 1, "passed": 1}}
                }), encoding="utf-8")
                trials.append(dict(
                    ident,
                    label=lbl,
                    skillbank_hash=f"arm_sb_hash_{lbl}",  # Independent per-arm Skill hash (allowed to vary!)
                    model_api_results=True,
                    task_success=True,
                    infra_ok=True,
                    failure_kind="passed",
                    input_files=[{"path": str(src_f), "sha256": src_sha}],
                ))

            if sc == "source_bundle_id_drift":
                trials[-1]["source_bundle_id"] = "DIFFERENT_BUNDLE"
            elif sc == "source_sha256_drift":
                trials[-1]["source_sha256"] = _H(b"different source")
                trials[-1]["input_files"] = []
            elif sc == "intervention_id_drift":
                trials[-1]["intervention_id"] = "DIFFERENT_INT"
            elif sc == "missing_source_sha256":
                trials[-1]["source_sha256"] = ""
                trials[-1]["input_files"] = []
            elif sc == "actual_file_hash_conflict":
                trials[-1]["input_files"] = [{"path": str(src_f), "sha256": _H(b"tampered_expected_hash")}]
            elif sc == "model_mismatch":
                trials[-1]["model"] = "DIFFERENT_MODEL"

            (run / "batch_results.json").write_text(json.dumps({"results": trials}), encoding="utf-8")
            parsed_rows, paired_csv, _, _ = b2_results.downstream_results(work, {"tasks": [task]})
            avg = b2_results.averages(parsed_rows, {"tasks": [task]})["paired_summary"]
            csv_statuses = sorted({r["status"] for r in paired_csv})
            csv_matches_stats = (
                (avg["matched_pair_count"] == 1 and csv_statuses == ["OBSERVED"])
                if exp_match
                else (avg["matched_pair_count"] == 0 and avg["rejected_pair_count"] == 1 and csv_statuses == ["REJECTED_CONTROL_MISMATCH"])
            )
            rows.append({
                "scenario": sc,
                "expected_matched": 1 if exp_match else 0,
                "averages_matched": avg["matched_pair_count"],
                "averages_rejected": avg["rejected_pair_count"],
                "csv_statuses": "|".join(csv_statuses),
                "csv_agrees_with_averages": csv_matches_stats,
                "passed": csv_matches_stats,
            })

    # Duplicate trial ID raises ValueError (no silent overwrite)
    dup_raised = False
    try:
        from downstream_eval.scoring.cohort_stats import summarize_by_arm
        t1 = TrialOutcome(TrialIdentity("e", "t", "p", "h1", "t1", "P01", "A", "m", "v"), "passed", {"c": True})
        t2 = TrialOutcome(TrialIdentity("e", "t", "p", "h2", "t1", "P01", "A", "m", "v"), "task_failure", {"c": False})
        summarize_by_arm([t1, t2])
    except ValueError:
        dup_raised = True
    rows.append({
        "scenario": "duplicate_trial_id_rejected",
        "expected_matched": 0,
        "averages_matched": 0,
        "averages_rejected": 1 if dup_raised else 0,
        "csv_statuses": "RAISED_VALUE_ERROR" if dup_raised else "SILENT_OVERWRITE",
        "csv_agrees_with_averages": dup_raised,
        "passed": dup_raised,
    })

    # Clean vs degraded cross-condition separation
    c0 = TrialOutcome(TrialIdentity("e1", "t1", "p1", "h1", "t1a", "P01", "OriginalSkill", "m1", "v1"),
                      "passed", {"c1": True}, source_bundle_id="sb1", source_sha256="aaa", intervention_id="i1",
                      parent_source_id="parent1", variant_id="D0", source_provenance_status="VERIFIED")
    c1 = TrialOutcome(TrialIdentity("e1", "t1", "p1", "h2", "t1b", "P01", "ImprovedSkill", "m1", "v1"),
                      "task_failure", {"c1": False}, source_bundle_id="sb1", source_sha256="aaa", intervention_id="i1",
                      parent_source_id="parent1", variant_id="D1", source_provenance_status="VERIFIED")
    from downstream_eval.scoring.cohort_stats import pair_arms
    same_cond_reject = pair_arms([c0, c1], baseline_arm="OriginalSkill", treatment_arm="ImprovedSkill", require_verified_provenance=True)
    c1_same_arm = TrialOutcome(TrialIdentity("e1", "t1", "p1", "h2", "t1b", "P01", "OriginalSkill", "m1", "v1"),
                               "task_failure", {"c1": False}, source_bundle_id="sb1", source_sha256="bbb", intervention_id="i1",
                               parent_source_id="parent1", variant_id="D1", source_provenance_status="VERIFIED")
    deg_pair = pair_cross_condition_degradation([c0, c1_same_arm], arm="OriginalSkill", clean_variant="D0", degraded_variant="D1")
    ok_deg = (same_cond_reject["matched_pair_count"] == 0 and same_cond_reject["rejected_pair_count"] == 1 and deg_pair["matched_pair_count"] == 1)
    rows.append({
        "scenario": "clean_vs_degraded_separated_from_same_condition",
        "expected_matched": 0,
        "averages_matched": same_cond_reject["matched_pair_count"],
        "averages_rejected": same_cond_reject["rejected_pair_count"],
        "csv_statuses": f"cross_cond_matched={deg_pair['matched_pair_count']}",
        "csv_agrees_with_averages": ok_deg,
        "passed": ok_deg,
    })

    # Review enhancement entry + NOT_CONFIGURED never summarized as all_ten_layers_passed
    orig_b = b"---\nid: s1\nname: s1\ndescription: demo\n---\n\nCheck status.\n"
    _, audit = b2_review.apply_and_verify_enhancement(
        orig_b,
        body_replacements=[("Check status.", "Check official status.")],
        acceptance_kwargs={"source_text": "Check official status.", "required_literals": ["Check official status."]},
        required_layers=("1_file_integrity", "2_source_evidence_binding", "3_literal_constants"),
    )
    acc = audit["acceptance"]
    ok_rev = (not acc["all_ten_layers_passed"]) and (acc["not_configured_layer_count"] == 6) and (acc["overall_status"] == "PARTIAL_NOT_CONFIGURED")
    rows.append({
        "scenario": "review_enhancement_separates_NOT_CONFIGURED",
        "expected_matched": 0,
        "averages_matched": acc["passed_layer_count"],
        "averages_rejected": acc["not_configured_layer_count"],
        "csv_statuses": acc["overall_status"],
        "csv_agrees_with_averages": ok_rev,
        "passed": ok_rev,
    })

    return rows, {"passed": sum(r["passed"] for r in rows), "total": len(rows)}


# ==============================================================================
# PART 3: Minimal Viable SkillBank Bridge + Real Formal Mock Delivery (b218 & b219)
# ==============================================================================
def run_part3_skillbank_bridge_and_delivery(
    lab: pathlib.Path,
    dk: Dict[str, Dict[str, Any]],
    out_dir: pathlib.Path,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    all_traces: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {}

    targets = [
        (
            "b218",
            "recipe_rewrite_validator_001",
            lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly/b218/skills",
            lab / "runs/eval/sgb/B2_V2_Pilot_4Arm_20261225_r2/workspace/tasks/public/recipe_rewrite_validator_001/instruction.md",
        ),
        (
            "b219",
            "center_authority_lift_adjudicator_001",
            lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly/b219/skills",
            lab / "runs/eval/sgb/B2_V2_RS_b219_20261227/workspace/tasks/public/center_authority_lift_adjudicator_001/instruction.md",
        ),
    ]

    for case_code, task_id, orig_bank, pub_ins_path in targets:
        src_doc = dk[case_code]
        pub_ins = pub_ins_path.read_text(encoding="utf-8-sig")
        cand_out = out_dir / "candidate_banks" / case_code

        build = compile_r331_skillbank_candidate(
            source_text=src_doc["text"],
            original_bank_dir=orig_bank,
            out_candidate_dir=cand_out,
            source_id=src_doc["source_id"],
            skill_id=f"r331-verified-rules-{case_code}",
            block_on_conflict=True,
        )
        assert not build.blocked_due_to_conflict, f"Unexpected conflict on clean {case_code}: {build.conflicts_with_existing}"

        # Run formal SkillUseGuard + SkillUseTransport + MockTransport on BOTH OriginalSkill and R33EnhancedSkill
        # Selecting ALL skills in each bank (matching full-bank delivery mode, preserving original ordering!)
        orig_ids = sorted(p.relative_to(orig_bank).parts[0] for p in orig_bank.rglob("SKILL.md"))
        enh_dir = pathlib.Path(build.candidate_bank_dir)
        enh_ids = sorted(p.relative_to(enh_dir).parts[0] for p in enh_dir.rglob("SKILL.md"))

        deliv_orig = run_formal_mock_delivery_audit(
            task_id=task_id,
            arm_name="OriginalSkill",
            skills_dir=orig_bank,
            public_instruction_text=pub_ins,
            select_skill_ids=orig_ids,
            trace_items=build.compiled_items,
        )
        deliv_enh = run_formal_mock_delivery_audit(
            task_id=task_id,
            arm_name="R33EnhancedSkill",
            skills_dir=enh_dir,
            public_instruction_text=pub_ins,
            select_skill_ids=enh_ids,
            trace_items=build.compiled_items,
        )
        all_traces.extend(deliv_orig["traces"])
        all_traces.extend(deliv_enh["traces"])

        # DirectDoc token estimate (symmetric public instruction + full source document)
        direct_bytes = len((pub_ins + "\n\n" + src_doc["text"]).encode("utf-8"))
        summary[case_code] = {
            "task_id": task_id,
            "source_id": src_doc["source_id"],
            "source_sha256": build.source_sha256,
            "public_instruction_sha256": deliv_orig["public_instruction_sha256"],
            "symmetric_public_instruction_verified": deliv_orig["public_instruction_sha256"] == deliv_enh["public_instruction_sha256"],
            "original_skill_count": build.original_skill_count,
            "candidate_skill_count": build.candidate_skill_count,
            "original_total_bytes": build.original_total_bytes,
            "candidate_total_bytes": build.candidate_total_bytes,
            "delta_bytes": build.delta_bytes,
            "compiled_items_count": len(build.compiled_items),
            "duplicates_in_existing": len(build.duplicate_items_in_existing),
            "conflicts_with_existing": len(build.conflicts_with_existing),
            "original_exact_delivered": sum(t["exact_match_delivered"] for t in deliv_orig["traces"]),
            "enhanced_exact_delivered": sum(t["exact_match_delivered"] for t in deliv_enh["traces"]),
            "original_req2_bytes": deliv_orig["request_2_bytes"],
            "enhanced_req2_bytes": deliv_enh["request_2_bytes"],
            "req2_delta_bytes": deliv_enh["request_2_bytes"] - deliv_orig["request_2_bytes"],
            "estimated_tokens_directdoc": max(1, direct_bytes // 4),
            "estimated_tokens_original_req2": deliv_orig["estimated_req2_tokens"],
            "estimated_tokens_enhanced_req2": deliv_enh["estimated_req2_tokens"],
            "provenance_index_path": build.provenance_index_path,
        }

    # Conflict-blocking negative control
    with tempfile.TemporaryDirectory() as td:
        troot = pathlib.Path(td)
        bad_bank = troot / "bad_bank"
        (bad_bank / "s0").mkdir(parents=True)
        (bad_bank / "s0" / "SKILL.md").write_text(
            '---\nid: s0\nname: s0\ndescription: conflict test\n---\n\nNever use "Exact synthetic anchor phrase here!".\n',
            encoding="utf-8",
        )
        c_res = compile_r331_skillbank_candidate(
            source_text='# System Context\nAlways write "Exact synthetic anchor phrase here!".\n',
            original_bank_dir=bad_bank,
            out_candidate_dir=troot / "out_c",
            source_id="conflict-ctrl",
            block_on_conflict=True,
        )
        summary["conflict_blocking_negative_control"] = {
            "blocked_due_to_conflict": c_res.blocked_due_to_conflict,
            "conflicts_detected": len(c_res.conflicts_with_existing),
            "co_injection_prevented": c_res.candidate_skill_count == c_res.original_skill_count,
        }

    return all_traces, summary


# ==============================================================================
# PART 4: b208 Bidirectional Semantic Self-Consistent Check (Both Values Extracted!)
# ==============================================================================
def run_part4_b208_bidirectional(dk: Dict[str, Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    suite = build_dev_metamorphic_suite(dk)
    b208 = [i for i in suite if i["doc_case"] == "b208"]
    base = next(i for i in b208 if i["variant"] == "original")
    flip = next(i for i in b208 if i["variant"] == "reverse_direction")
    old_line = next(l for l in base["text"].splitlines() if "that slide is outdated and superseded" in l)
    # Preserve the 50% cap claim explicitly so BOTH 40.0 and 50.0 are always extracted!
    prefix_50 = old_line.split(";")[0] + "."
    assert "50%" in prefix_50

    def _make_sem_fixture(rel_sentence: str) -> str:
        return base["text"].replace(old_line, f"{prefix_50} {rel_sentence}")

    cases = [
        ("original", base["text"], "RESOLVED:40.0", True),
        ("mechanical_flip_adjudication_pending", flip["text"], "REVIEW_REQUIRED", False),
        ("semantic_direct_40_over_50", _make_sem_fixture("The 40% cap on Anglophone works supersedes the 50% cap on Anglophone works."), "RESOLVED:40.0", True),
        ("semantic_direct_50_over_40", _make_sem_fixture("The 50% cap on Anglophone works supersedes the 40% cap on Anglophone works."), "RESOLVED:50.0", True),
        ("semantic_passive_40_over_50", _make_sem_fixture("The 50% cap on Anglophone works is superseded by the 40% cap on Anglophone works."), "RESOLVED:40.0", True),
        ("semantic_passive_50_over_40", _make_sem_fixture("The 40% cap on Anglophone works is superseded by the 50% cap on Anglophone works."), "RESOLVED:50.0", True),
    ]

    rows: List[Dict[str, Any]] = []
    for mode, text, exp, expect_edge_gain in cases:
        ir, _, ok, _ = r33._rt(extract_b_r33(text))
        assert ok
        q = base["query"]
        extracted_vals = sorted({
            str(c.value) for c in ir.claims
            if c.scope_id == q["scope_id"] and c.claim_kind == q["claim_kind"] and "anglophone" in c.target_object.lower()
        })
        res_with = r33.execute_r33_query(ir, q, method="graph_plus_joint")
        res_local = r33.execute_r33_query(ir, q, method="local_direct")
        res_no = r33.execute_r33_query(replace(ir, precedence_edges=[]), q, method="graph_plus_joint")
        act_with = f"{res_with['status']}:{res_with.get('value')}"
        act_no = f"{res_no['status']}:{res_no.get('value')}"
        edges_used = len(res_with.get("edges_used", []))
        both_vals = ("40.0" in extracted_vals and "50.0" in extracted_vals)
        # Never count an answer with edges_used == 0 as edge/relation gain!
        genuine_edge_gain = (act_with == exp) and (act_no != exp) and (edges_used > 0) and both_vals
        passed = (
            (act_with == "CONFLICT:None" and edges_used == 0)
            if exp == "REVIEW_REQUIRED"
            else genuine_edge_gain
        )
        rows.append({
            "mode": mode,
            "diagnostic_expected": exp,
            "extracted_anglophone_values": "|".join(extracted_vals),
            "both_40_and_50_extracted": both_vals,
            "no_edges_output": act_no,
            "local_direct_output": f"{res_local['status']}:{res_local.get('value')}",
            "with_edges_output": act_with,
            "verified_edges": len(ir.precedence_edges),
            "edges_used": edges_used,
            "genuine_direct_edge_gain": genuine_edge_gain,
            "graph_beats_local": (res_with["status"] != res_local["status"] or res_with.get("value") != res_local.get("value")),
            "passed": passed,
        })

    summary = {
        "semantic_4_variants_all_both_vals_extracted": all(r["both_40_and_50_extracted"] for r in rows if r["mode"].startswith("semantic_")),
        "semantic_4_variants_all_genuine_edge_gain": all(r["genuine_direct_edge_gain"] for r in rows if r["mode"].startswith("semantic_")),
        "mechanical_flip_kept_unmodified_as_pending": any(r["mode"] == "mechanical_flip_adjudication_pending" and r["with_edges_output"] == "CONFLICT:None" for r in rows),
        "graph_beats_local_on_b208": any(r["graph_beats_local"] for r in rows),
    }
    return rows, summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--dev-packages", type=pathlib.Path, required=True)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    all_41 = load_partitioned_41_sources(lab)
    dk = {d["case"]: d for d in all_41 if d["doc_type"] == "domain_knowledge_doc"}

    p1_b219, p1_syn, p1_sum = run_part1_contract_v2(lab, dk, args.dev_packages.resolve())
    p2_rows, p2_sum = run_part2_strict_pairing_e2e()
    p3_traces, p3_sum = run_part3_skillbank_bridge_and_delivery(lab, dk, out)
    p4_rows, p4_sum = run_part4_b208_bidirectional(dk)

    write_csv(out / "01_contract_v2_probes_and_b219.csv", p1_b219)
    write_csv(out / "01b_contract_v2_unseen_synthetic_domains.csv", p1_syn)
    write_csv(out / "02_strict_pairing_producer_to_csv.csv", p2_rows)
    write_csv(out / "03_skillbank_bridge_delivery_traces.csv", p3_traces)
    write_csv(out / "04_b208_bidirectional_with_and_without_edges.csv", p4_rows)
    (out / "03b_skillbank_bridge_summary.json").write_text(json.dumps(p3_sum, indent=2, ensure_ascii=False), encoding="utf-8")

    full_summary = {
        "part1_contract_v2": p1_sum,
        "part2_strict_pairing_and_review": p2_sum,
        "part3_skillbank_bridge_delivery": p3_sum,
        "part4_b208_bidirectional": p4_sum,
        "real_agent_and_official_oracle_executed": False,
        "paid_api_calls": 0,
    }
    (out / "05_R331_summary.json").write_text(json.dumps(full_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(full_summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
