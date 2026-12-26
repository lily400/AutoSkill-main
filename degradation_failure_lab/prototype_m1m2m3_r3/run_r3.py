"""CLI Runner for R3 Two-Layer Offline Evaluation, Fair 3-Method Comparison & Artifact Export.

Layer 1: Frozen R2 vs R3 parsing & evidence attribution on b207 (original / headers_only / unrelated_hotfix_only),
         plus b219 role/package/stress checks and b218 zero-conflict protection.
Layer 2: Fair 3-method comparison ('flat' vs 'scoped_local' vs 'scoped_graph_joint') on identical rendered SKILL.md
         artifacts across the manifest-pinned source-bundle benchmark + dev regressions.

Zero network calls, zero paid APIs, zero edits to R1, R2, official AutoSkill-main, or Oracle.
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
import pathlib
import re
import sys
from typing import Any, Dict, List

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
if str(LAB_ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT_DEFAULT))

from prototype_m1m2m3_r2 import generator as r2_gen, skill_parser as r2_sp
from prototype_m1m2m3_r3.benchmarks.scorer import score_pinned_bundles
from prototype_m1m2m3_r3.resolvers import METHODS, execute_r3_query
from prototype_m1m2m3_r3.scoped_parser import parse_document_to_r3_ir
from prototype_m1m2m3_r3.skill_codec import (
    generate_r3_skill_variants,
    parse_r3_skillbank,
    render_r3_markdown_block,
    verify_r3_roundtrip_fidelity,
)


def load_skillbank(skills_dir: pathlib.Path) -> Dict[str, str]:
    return {p.parent.name: p.read_text(encoding="utf-8") for p in sorted(skills_dir.rglob("SKILL.md"))}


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


def run_layer1_b207_r2_vs_r3(lab: pathlib.Path) -> Dict[str, Any]:
    """Compare frozen R2 vs R3 parsing across original, headers_only, and unrelated_hotfix_only on b207."""
    base = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1"
    src = (base / "diagnostics/b207/context.md").read_text(encoding="utf-8")
    orig_skills = load_skillbank(base / "A_Original_ReadOnly/b207/skills")

    changed_headers = re.sub(r"^(?:\[Artifacts\]|Component 3: Artifacts|Artifacts)$", "[Component 3: Artifacts]", src, flags=re.M)
    changed_hotfix = src.replace("Hotfix Note v1.3a (Patch Memo)", "Hotfix Note v9.3a (Patch Memo)")
    inputs = {
        "original": src,
        "headers_only": changed_headers,
        "unrelated_hotfix_only": changed_hotfix,
    }

    # Dev checkpoints (NOT hardcoded in parser; purely evaluation checkpoints!)
    expected_checkpoints = {
        84: ("Q1", 42.0, "v3.2"),
        445: ("Q4", 40.0, None),
        763: ("Q7", 30.0, "v4.2"),
        858: ("Q8", 28.0, None),
        968: ("Q9", 56.0, None),
    }

    comparison_rows = []
    r3_original_skill_sample = None
    r3_original_parsed = None
    r3_variants_projection = {}

    for vname, text in inputs.items():
        # Frozen R2 rendered & parsed back
        r2_bank = r2_gen.generate_four_arm_artifacts(text, orig_skills, max_target_files=1)["rendered_banks"]["m1_plus_m2"]
        r2_card = r2_sp.parse_rendered_skillbank(r2_bank)
        r2_thrs = [(t.line, t.value, t.version_tag) for t in r2_card.threshold_rules]
        r2_by_line = {t.line: (t.value, t.version_tag) for t in r2_card.threshold_rules}
        r2_recall = sum(1 for ln in expected_checkpoints if ln in r2_by_line)
        r2_ver_bleed = sum(
            1 for ln, (_, _, exp_v) in expected_checkpoints.items()
            if ln in r2_by_line and r2_by_line[ln][1] != exp_v
        )
        r2_fp = sum(1 for t in r2_card.threshold_rules if t.line not in expected_checkpoints)

        # R3 rendered & parsed back from actual SKILL.md
        r3_gen_out = generate_r3_skill_variants(text, orig_skills)
        r3_parsed = parse_r3_skillbank(r3_gen_out["rendered_banks"]["m1_plus_m2"])
        r3_fid = verify_r3_roundtrip_fidelity(r3_gen_out["arm_irs"]["m1_plus_m2"], r3_parsed)
        r3_thrs = [c for c in r3_parsed.claims if c.claim_kind == "THRESHOLD"]
        r3_by_line = {c.line: (c.scope_id, float(c.value), c.local_version, c.version_source, c.artifact_id) for c in r3_thrs}
        r3_recall = sum(1 for ln in expected_checkpoints if ln in r3_by_line)
        r3_ver_bleed = sum(
            1 for ln, (_, _, exp_v) in expected_checkpoints.items()
            if ln in r3_by_line and r3_by_line[ln][2] != exp_v
        )
        r3_scope_ok = sum(
            1 for ln, (exp_sc, exp_val, exp_v) in expected_checkpoints.items()
            if ln in r3_by_line and r3_by_line[ln][0] == exp_sc and r3_by_line[ln][1] == exp_val and r3_by_line[ln][2] == exp_v
        )
        r3_fp = sum(1 for c in r3_thrs if c.line not in expected_checkpoints)

        r3_variants_projection[vname] = sorted(
            (c.scope_id, c.artifact_id, c.target_object, float(c.value), c.local_version, c.version_source, c.line)
            for c in r3_thrs
        )

        if vname == "original":
            tid = r3_gen_out["target_skill_id"]
            r3_original_skill_sample = r3_gen_out["rendered_banks"]["m1_plus_m2"][tid]
            r3_original_parsed = r3_parsed

        comparison_rows.append({
            "input_variant": vname,
            "parser": "R2_frozen",
            "checkpoint_recall_5": r2_recall,
            "false_positive_thresholds": r2_fp,
            "version_attribution_errors": r2_ver_bleed,
            "scope_and_version_exact_5": 0,  # R2 lacks scope attribution
            "roundtrip_fidelity_ok": True,
            "extracted_summary": r2_thrs,
        })
        comparison_rows.append({
            "input_variant": vname,
            "parser": "R3_scoped",
            "checkpoint_recall_5": r3_recall,
            "false_positive_thresholds": r3_fp,
            "version_attribution_errors": r3_ver_bleed,
            "scope_and_version_exact_5": r3_scope_ok,
            "roundtrip_fidelity_ok": r3_fid["fidelity_ok"],
            "extracted_summary": [(c.line, c.scope_id, c.artifact_id, float(c.value), c.local_version, c.version_source) for c in r3_thrs],
        })

    # Three-method decisions on R3's parsed b207 SKILL.md (None + Q1/Q4/Q7/Q8/Q9)
    b207_method_rows = []
    for scope in [None, "Q1", "Q4", "Q7", "Q8", "Q9"]:
        for m in METHODS:
            res = execute_r3_query(
                r3_original_parsed,
                "",
                {"query_type": "threshold_check", "target_object": "main wall", "unit": "day", "scope_id": scope, "observed_value": 41},
                method=m,
            )
            b207_method_rows.append({
                "task_id": "b207",
                "scope_query": str(scope),
                "method": m,
                "status": res["status"],
                "reason": res["reason"],
                "limit": res.get("limit"),
                "decision_at_41": res.get("decision"),
                "versions": res.get("versions", []),
            })

    # Check original prose bank -> NOT_CONSUMABLE
    orig_parsed = parse_r3_skillbank(orig_skills)
    orig_decision = execute_r3_query(
        orig_parsed, "", {"query_type": "threshold_check", "target_object": "main wall", "unit": "day", "scope_id": "Q1"}, method="scoped_graph_joint"
    )

    return {
        "layer1_rows": comparison_rows,
        "r3_three_variant_invariance": (
            r3_variants_projection["original"] == r3_variants_projection["headers_only"] == r3_variants_projection["unrelated_hotfix_only"]
        ),
        "b207_method_decisions": b207_method_rows,
        "b207_original_prose_decision": orig_decision,
        "b207_rendered_skill_sample": r3_original_skill_sample,
        "b207_graph_evidence_sample": [c.__dict__ for c in r3_original_parsed.claims if c.claim_kind == "THRESHOLD"],
    }


def run_b219_and_b218_checks(lab: pathlib.Path) -> Dict[str, Any]:
    """Run b219 role/package/stress checks (official contract vs stress diagnostics separated) & b218 protection."""
    base = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1"
    pub = lab / "runs/eval/sgb/B2_V2_Pilot_4Arm_20261226_r2/workspace/tasks/public"

    # b219
    b219_src = (base / "diagnostics/b219/context.md").read_text(encoding="utf-8")
    b219_skills = load_skillbank(base / "A_Original_ReadOnly/b219/skills")
    b219_inst = (pub / "center_authority_lift_adjudicator_001/instruction.md").read_text(encoding="utf-8")
    b219_gen = generate_r3_skill_variants(b219_src, b219_skills)
    b219_parsed = parse_r3_skillbank(b219_gen["rendered_banks"]["m1_plus_m2"])
    b219_orig_parsed = parse_r3_skillbank(b219_skills)

    def pk(uid, role, status="official", supersedes=None):
        return {"package_id": uid, "source_role": role, "status": status, "supersedes": supersedes, "votes": {"side_left": "PASS", "side_right": "PASS"}}

    a, b = pk("a", "Tournament Director"), pk("b", "Tournament Director")
    b_sup_a = pk("b", "Tournament Director", supersedes="a")
    b219_cases = [
        ("b219_official_priority_fwd", "OFFICIAL_CONTRACT_TEST", False, [a, b_sup_a], "RESOLVED", "b"),
        ("b219_official_priority_rev", "OFFICIAL_CONTRACT_TEST", False, [b_sup_a, a], "RESOLVED", "b"),
        ("b219_official_draft_override", "OFFICIAL_CONTRACT_TEST", False, [a, pk("b", "Tournament Director", "draft", "a")], "RESOLVED", "a"),
        ("b219_official_nonauth_override", "OFFICIAL_CONTRACT_TEST", False, [a, pk("s", "Spectator", "official", "a")], "RESOLVED", "a"),
        ("b219_stress_tie_ab", "STRESS_DIAGNOSTIC_ONLY", True, [a, b], "CONFLICT", None),
        ("b219_stress_tie_ba", "STRESS_DIAGNOSTIC_ONLY", True, [b, a], "CONFLICT", None),
        ("b219_stress_cycle_ab", "STRESS_DIAGNOSTIC_ONLY", True, [pk("a", "Tournament Director", supersedes="b"), b_sup_a], "CONFLICT", None),
    ]
    b219_rows = []
    for cid, kind, strict_tie, cands, exp_st, exp_pkg in b219_cases:
        for m in METHODS:
            res = execute_r3_query(
                b219_parsed, b219_inst,
                {"query_type": "package_selection", "decision_packages": cands, "strict_tie_diagnostic": strict_tie},
                method=m,
            )
            b219_rows.append({
                "task_id": "b219", "case_id": cid, "test_category": kind, "method": m,
                "expected": f"{exp_st}|{exp_pkg}", "actual": f"{res['status']}|{res.get('source_package_id')}",
                "reason": res.get("reason"), "diagnostic_status": res.get("diagnostic_status"),
                "to": res.get("to"),
                "matched": (res["status"] == exp_st and res.get("source_package_id") == exp_pkg),
            })

    # Provider-only swap & recipient-only swap on b219 (separate role verification)
    src_p_swap = b219_src.replace("receive the Referee Decision Package from the Tournament Director", "receive the Referee Decision Package from the Chief Scrutineer", 1)
    ps_parsed = parse_r3_skillbank({"s": "# Skill\n" + render_r3_markdown_block(parse_document_to_r3_ir(src_p_swap))})
    ps_res = execute_r3_query(ps_parsed, b219_inst, {"query_type": "package_selection", "decision_packages": [pk("p_td", "Tournament Director"), pk("p_cs", "Chief Scrutineer")]}, method="scoped_graph_joint")

    src_r_swap = b219_src.replace("provide to the Tournament Director", "provide to the Scoring Secretary", 1)
    rs_parsed = parse_r3_skillbank({"s": "# Skill\n" + render_r3_markdown_block(parse_document_to_r3_ir(src_r_swap))})
    rs_res = execute_r3_query(rs_parsed, b219_inst, {"query_type": "package_selection", "decision_packages": [pk("p_td", "Tournament Director"), pk("p_ss", "Scoring Secretary")]}, method="scoped_graph_joint")

    # b218 zero-conflict protection
    b218_src = (base / "diagnostics/b218/context.md").read_text(encoding="utf-8")
    b218_skills = load_skillbank(base / "A_Original_ReadOnly/b218/skills")
    b218_inst = (pub / "recipe_rewrite_validator_001/instruction.md").read_text(encoding="utf-8")
    b218_gen = generate_r3_skill_variants(b218_src, b218_skills)
    b218_parsed = parse_r3_skillbank(b218_gen["rendered_banks"]["m1_plus_m2"])
    exact_g = "Hello fellow keto enthusiast! Let's help you get to ketosis with some delicious vegan keto meals!."
    b218_rows = []
    for cid, ct, q, exp in [
        ("b218_example_not_mandated_upstream", "", {"query_type": "phrase_and_title", "greeting": "Hi!"}, "EXAMPLE_ONLY_NOT_MANDATED"),
        ("b218_verbatim_and_exact_vs_kw_pass", b218_inst, {"query_type": "phrase_and_title", "greeting": exact_g, "primary_title": "Creamy Vegan Saag Paneer", "secondary_title": "Low Carb Vegan Carrot Cake Bars"}, "PASS"),
        ("b218_paraphrase_greeting_fail", b218_inst, {"query_type": "phrase_and_title", "greeting": "Hello keto friend!", "primary_title": "Creamy Vegan Saag Paneer", "secondary_title": "Low Carb Vegan Carrot Cake Bars"}, "FAIL"),
        ("b218_nonexact_dessert_fail", b218_inst, {"query_type": "phrase_and_title", "greeting": exact_g, "primary_title": "Creamy Vegan Saag Paneer", "secondary_title": "Carrot Cake Squares"}, "FAIL"),
    ]:
        res = execute_r3_query(b218_parsed, ct, q, method="scoped_graph_joint")
        b218_rows.append({"task_id": "b218", "case_id": cid, "expected": exp, "actual": res["verdict"], "matched": res["verdict"] == exp})

    return {
        "b219_rows": b219_rows,
        "b219_role_separation_swaps": {
            "provider_swap_only": {"to": ps_res.get("to"), "pkg": ps_res.get("source_package_id"), "ok": ps_res.get("to") == "Tournament Director" and ps_res.get("source_package_id") == "p_cs"},
            "recipient_swap_only": {"to": rs_res.get("to"), "pkg": rs_res.get("source_package_id"), "ok": rs_res.get("to") == "Scoring Secretary" and rs_res.get("source_package_id") == "p_td"},
        },
        "b219_original_prose_not_consumable": (not b219_orig_parsed.consumable),
        "b218_rows": b218_rows,
        "b219_sample_skill": b219_gen["rendered_banks"]["m1_plus_m2"][b219_gen["target_skill_id"]],
        "b218_sample_skill": b218_gen["rendered_banks"]["m1_plus_m2"][b218_gen["target_skill_id"]],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Run R3 two-layer evaluation & export artifacts.")
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    samples = out / "rendered_skills_and_graphs"
    samples.mkdir(parents=True, exist_ok=True)

    # Layer 1: R2 vs R3 parsing & b207 3-way invariance + b219/b218 checks
    l1 = run_layer1_b207_r2_vs_r3(lab)
    dev_219_218 = run_b219_and_b218_checks(lab)

    # Layer 2: Manifest-pinned fair 3-method comparison
    l2 = score_pinned_bundles()

    # Save rendered skill & graph samples
    (samples / "b207_r3_m1_plus_m2_skill.md").write_text(l1["b207_rendered_skill_sample"], encoding="utf-8")
    (samples / "b207_r3_threshold_graph_evidence.json").write_text(json.dumps(l1["b207_graph_evidence_sample"], ensure_ascii=False, indent=2), encoding="utf-8")
    (samples / "b219_r3_m1_plus_m2_skill.md").write_text(dev_219_218["b219_sample_skill"], encoding="utf-8")
    (samples / "b218_r3_m1_plus_m2_skill.md").write_text(dev_219_218["b218_sample_skill"], encoding="utf-8")

    # Export CSVs & JSONs
    write_csv(out / "02_Layer1_b207_R2与R3解析对比.csv", l1["layer1_rows"])
    write_csv(out / "03_Layer1_b207_三方法作用域决策.csv", l1["b207_method_decisions"])
    write_csv(out / "04_b219包资格与压力诊断_b218无冲突保护.csv", dev_219_218["b219_rows"])
    write_csv(out / "04b_b218无冲突保护结果.csv", dev_219_218["b218_rows"])
    write_csv(out / "05_Layer2_三方法公平对照22项明细.csv", l2["rows"])

    pred_digest = sha256(json.dumps(l2["rows"], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    summary_json = {
        "pinned_bundles_sha256": l2["bundles_sha256"],
        "layer2_predictions_sha256": pred_digest,
        "b207_three_variant_invariance": l1["r3_three_variant_invariance"],
        "b207_original_prose_status": l1["b207_original_prose_decision"]["status"],
        "b219_role_separation_swaps": dev_219_218["b219_role_separation_swaps"],
        "b218_all_passed": all(r["matched"] for r in dev_219_218["b218_rows"]),
        "layer2_summary": l2["summary"],
        "layer2_delta_m3_vs_m2": l2["delta_m3_vs_m2"],
    }
    (out / "06_R3汇总与哈希清单.json").write_text(json.dumps(summary_json, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== R3 OFFLINE TWO-LAYER EVALUATION SUMMARY ===")
    print("Layer 1 b207 3-variant invariance (original == headers_only == unrelated_hotfix_only):", l1["r3_three_variant_invariance"])
    print("Layer 1 b219 role separation swaps:", dev_219_218["b219_role_separation_swaps"])
    print("Layer 1 b218 zero-conflict protection:", sum(r["matched"] for r in dev_219_218["b218_rows"]), "/", len(dev_219_218["b218_rows"]))
    print("Layer 2 Fair 3-Method Comparison (N=22 pinned synthetic mechanism cases):")
    for m in METHODS:
        s = l2["summary"][m]
        print(f"  {m:20s}: {s['passed']:2d}/{s['total']} | {s['buckets']}")
    print("Method 3 vs Method 2 delta:", l2["delta_m3_vs_m2"])
    print("Pinned bundles SHA256:", l2["bundles_sha256"][:16], "| Predictions SHA256:", pred_digest[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
