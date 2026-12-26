"""CLI Runner for Offline M1+M2+M3 Prototype Verification & Deliverable Export.

Zero network calls, zero paid APIs, zero edits to frozen SkillBanks or official AutoSkill code.
Usage:
    python -I -B -m prototype_m1m2m3.run_experiment --lab-root <path> --out-dir <path>
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import asdict
from hashlib import sha256
import json
import pathlib
import sys
from typing import Any, Dict, List

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
if str(LAB_ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT_DEFAULT))

from prototype_m1m2m3.compiler import compile_upstream, measure_variant_diffs, render_four_variants
from prototype_m1m2m3.downstream_merge import merge_with_public_contract
from prototype_m1m2m3.m3_verifier import (
    CONFIGS,
    run_unseen_synthetic_suite,
    verify_b207_counterfactuals,
    verify_b218_counterfactuals,
    verify_b219_counterfactuals,
)

DEV_TASK_SPECS = [
    ("b207", "wall_setting_scheduler_002"),
    ("b218", "recipe_rewrite_validator_001"),
    ("b219", "center_authority_lift_adjudicator_001"),
]


def load_skillbank(skills_dir: pathlib.Path) -> Dict[str, str]:
    skills: Dict[str, str] = {}
    for p in sorted(skills_dir.rglob("SKILL.md")):
        skills[p.parent.name] = p.read_text(encoding="utf-8")
    return skills


def sha256_file(path: pathlib.Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def write_csv(path: pathlib.Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def main() -> int:
    ap = argparse.ArgumentParser(description="Run offline M1+M2+M3 prototype verification & export artifacts.")
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    diag_base = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics"
    orig_base = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly"
    pub_base = lab / "runs/eval/sgb/B2_V2_Pilot_4Arm_20261226_r2/workspace/tasks/public"

    input_manifest: List[Dict[str, Any]] = []
    extraction_bundle: Dict[str, Any] = {}
    evidence_rows: List[Dict[str, Any]] = []
    diff_rows: List[Dict[str, Any]] = []
    merged_bundle: Dict[str, Any] = {}
    all_cf_results: List[Dict[str, Any]] = []

    rendered_samples_dir = out / "rendered_skill_diffs"
    rendered_samples_dir.mkdir(parents=True, exist_ok=True)

    for tid, slug in DEV_TASK_SPECS:
        src_path = diag_base / tid / "context.md"
        skills_dir = orig_base / tid / "skills"
        inst_path = pub_base / slug / "instruction.md"

        src_text = src_path.read_text(encoding="utf-8")
        orig_skills = load_skillbank(skills_dir)
        inst_text = inst_path.read_text(encoding="utf-8")

        orig_concat = "\n\n".join(orig_skills[k] for k in sorted(orig_skills))
        input_manifest.append({
            "task_id": tid,
            "task_slug": slug,
            "source_path": str(src_path),
            "source_sha256": sha256_file(src_path),
            "source_bytes": src_path.stat().st_size,
            "original_skills_dir": str(skills_dir),
            "original_skills_count": len(orig_skills),
            "original_skills_concat_sha256": sha256(orig_concat.encode("utf-8")).hexdigest(),
            "public_instruction_path": str(inst_path),
            "public_instruction_sha256": sha256_file(inst_path),
        })

        # 1. STRICTLY UPSTREAM COMPILATION (NEVER receives instruction.md!)
        ir = compile_upstream(src_text, orig_skills, source_label=f"{tid}/context.md")
        target_ids, variants = render_four_variants(ir, orig_skills, max_files=8)
        diffs = measure_variant_diffs(target_ids, variants)
        for d in diffs:
            diff_rows.append({"task_id": tid, **d})

        # Save one representative rendered Skill file per variant for human audit
        if target_ids:
            rep_id = target_ids[0]
            for cfg in CONFIGS:
                (rendered_samples_dir / f"{tid}_{rep_id[:8]}_{cfg}.md").write_text(
                    variants[cfg][rep_id], encoding="utf-8"
                )

        extraction_bundle[tid] = {
            "upstream_ir": ir.to_dict(),
            "fixed_target_skill_ids": target_ids,
        }

        # Flatten auditable evidence rows for CSV
        for a in ir.anchors:
            evidence_rows.append({
                "task_id": tid, "module": "M1_ANCHOR", "item_id": a.anchor_id,
                "kind": a.category, "binding_or_status": a.binding_level,
                "line": a.line, "section": a.section_kind, "value": a.text, "quote": a.quote,
            })
        for f in ir.action_facts:
            evidence_rows.append({
                "task_id": tid, "module": "M1_ACTION", "item_id": f.fact_id,
                "kind": f"{f.action_kind}:{f.role_slot}:{f.direction}",
                "binding_or_status": f"{f.modality}|{f.exclusivity}",
                "line": f.line, "section": f.section_kind,
                "value": f"target={f.target_entity}; obj={f.object_text}", "quote": f.quote,
            })
        for r in ir.eligibility_rules:
            evidence_rows.append({
                "task_id": tid, "module": "M2_ELIGIBILITY", "item_id": r.rule_id,
                "kind": r.rule_kind, "binding_or_status": r.resolution_status,
                "line": r.line, "section": r.section_kind,
                "value": r.summary, "quote": r.quote,
            })
        for g in ir.upstream_gaps:
            evidence_rows.append({
                "task_id": tid, "module": "M2_UPSTREAM_GAP", "item_id": g.gap_id,
                "kind": g.category, "binding_or_status": "UNRECOVERABLE_UPSTREAM",
                "line": g.evidence_lines[0] if g.evidence_lines else 0,
                "section": "UPSTREAM_AUDIT", "value": g.description, "quote": g.why_unrecoverable_upstream,
            })

        # 2. SEPARATE DOWNSTREAM PUBLIC-CONTRACT MERGE (explicit provenance!)
        merged = merge_with_public_contract(ir, inst_text)
        merged_bundle[tid] = merged.to_dict()

        # 3. M3 INDEPENDENT COUNTERFACTUAL VERIFICATION
        if tid == "b207":
            cfs = verify_b207_counterfactuals(src_text, inst_text)
        elif tid == "b218":
            cfs = verify_b218_counterfactuals(src_text, inst_text)
        else:
            cfs = verify_b219_counterfactuals(src_text, inst_text)
        all_cf_results.extend(asdict(r) for r in cfs)

    # 4. UNSEEN SYNTHETIC MULTI-DOMAIN SUITE
    syn_results = run_unseen_synthetic_suite()

    # Summarize counterfactual matrix by suite x config
    cf_summary: Dict[str, Dict[str, Dict[str, int]]] = {}
    for row in all_cf_results:
        s, c = row["suite"], row["config"]
        cf_summary.setdefault(s, {}).setdefault(c, {"passed": 0, "total": 0})
        cf_summary[s][c]["total"] += 1
        if row["passed"]:
            cf_summary[s][c]["passed"] += 1

    syn_counts = Counter(r["classification"] for r in syn_results)

    # Write all structured outputs
    (out / "02_三任务输入哈希清单.json").write_text(
        json.dumps(input_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "02_三任务M1M2自动抽取证据明细.json").write_text(
        json.dumps({"upstream": extraction_bundle, "downstream_merged_provenance": merged_bundle}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(out / "02_三任务M1M2自动抽取证据明细.csv", evidence_rows)
    write_csv(out / "03_四配置SkillBank差异与Token统计.csv", diff_rows)
    (out / "04_b207_b218_b219四配置反例验证结果.json").write_text(
        json.dumps({"summary": cf_summary, "results": all_cf_results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(out / "04_b207_b218_b219四配置反例验证结果.csv", all_cf_results)
    (out / "05_未见合成材料泛化与失败案例统计.json").write_text(
        json.dumps({"counts": dict(syn_counts), "results": syn_results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(out / "05_未见合成材料泛化与失败案例统计.csv", syn_results)

    print("=== OFFLINE PROTOTYPE SUMMARY ===")
    for s, cfg_map in cf_summary.items():
        line = " | ".join(f"{c}: {cfg_map[c]['passed']}/{cfg_map[c]['total']}" for c in CONFIGS)
        print(f"  {s}: {line}")
    print(f"  Unseen Synthetic (N={len(syn_results)}): {dict(syn_counts)}")
    print("  Tokenizers:", sorted({d["tokenizer_kind"] for d in diff_rows}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
