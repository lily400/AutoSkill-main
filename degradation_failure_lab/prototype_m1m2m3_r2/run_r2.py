"""CLI Runner for R2 Arm-Blind Offline Verification & Deliverable Export.

Zero network calls, zero paid APIs, zero edits to R1, official AutoSkill-main, or Oracle.
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
import pathlib
import sys
from typing import Any, Dict, List

LAB_ROOT_DEFAULT = pathlib.Path(__file__).resolve().parents[1]
if str(LAB_ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT_DEFAULT))

from prototype_m1m2m3_r2.controls import (
    ARMS,
    run_challenges_regression,
    run_dev_tasks_four_layer_audit,
    run_single_rule_causal_perturbation,
)
from prototype_m1m2m3_r2.heldout_validation.scorer import score_frozen_heldout

DEV_TASK_SPECS = [
    ("b207", "wall_setting_scheduler_002"),
    ("b218", "recipe_rewrite_validator_001"),
    ("b219", "center_authority_lift_adjudicator_001"),
]


def load_skillbank(skills_dir: pathlib.Path) -> Dict[str, str]:
    return {p.parent.name: p.read_text(encoding="utf-8") for p in sorted(skills_dir.rglob("SKILL.md"))}


def sha256_file(path: pathlib.Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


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


def main() -> int:
    ap = argparse.ArgumentParser(description="Run R2 arm-blind offline experiments and export artifacts.")
    ap.add_argument("--lab-root", type=pathlib.Path, default=LAB_ROOT_DEFAULT)
    ap.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = ap.parse_args()

    lab = args.lab_root.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    diag_base = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/diagnostics"
    orig_base = lab / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/A_Original_ReadOnly"
    pub_base = lab / "runs/eval/sgb/B2_V2_Pilot_4Arm_20261226_r2/workspace/tasks/public"

    input_manifest = []
    all_bank_stats = []
    all_eval_rows = []
    all_invariance = {}
    all_fidelity = {}
    all_irs = {}

    samples_dir = out / "rendered_skill_samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    for tid, slug in DEV_TASK_SPECS:
        src_path = diag_base / tid / "context.md"
        skills_dir = orig_base / tid / "skills"
        inst_path = pub_base / slug / "instruction.md"

        src_text = src_path.read_text(encoding="utf-8")
        orig_skills = load_skillbank(skills_dir)
        inst_text = inst_path.read_text(encoding="utf-8")

        concat = "\n\n".join(orig_skills[k] for k in sorted(orig_skills))
        input_manifest.append({
            "task_id": tid,
            "task_slug": slug,
            "source_sha256": sha256_file(src_path),
            "original_skills_count": len(orig_skills),
            "original_skills_concat_sha256": sha256(concat.encode("utf-8")).hexdigest(),
            "public_instruction_sha256": sha256_file(inst_path),
        })

        audit = run_dev_tasks_four_layer_audit(tid, src_text, orig_skills, inst_text)
        for row in audit["bank_stats"]:
            all_bank_stats.append({"task_id": tid, **row})
        all_eval_rows.extend(audit["eval_rows"])
        all_invariance[tid] = audit["invariance_controls"]
        all_fidelity[tid] = audit["roundtrip_fidelity"]
        all_irs[tid] = audit["arm_irs"]

        if audit["sample_skill_id"]:
            sid8 = audit["sample_skill_id"][:8]
            for arm, txt in audit["rendered_samples"].items():
                (samples_dir / f"{tid}_{sid8}_{arm}.md").write_text(txt, encoding="utf-8")

    # Independent controls
    pert_rows = run_single_rule_causal_perturbation()
    chal_rows = run_challenges_regression()

    # Frozen held-out validation across m1_only, m2_only, m1_plus_m2 (via rendered Markdown!)
    heldout_summary = {}
    heldout_all_rows = []
    heldout_sha = None
    for arm in ("m1_only", "m2_only", "m1_plus_m2"):
        h_sha, counts, h_rows = score_frozen_heldout(arm_mode=arm, via_rendered_skill=True)
        heldout_sha = h_sha
        heldout_summary[arm] = {
            "passed": sum(1 for r in h_rows if r["passed"]),
            "total": len(h_rows),
            "counts": counts,
        }
        heldout_all_rows.extend(h_rows)

    # Export all outputs
    (out / "02_输入资产与匿名产物哈希清单.json").write_text(
        json.dumps({
            "dev_tasks": input_manifest,
            "frozen_heldout_cases_sha256": heldout_sha,
            "roundtrip_fidelity": all_fidelity,
            "invariance_controls": all_invariance,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(out / "03_四配置Skill渲染差异与Token统计.csv", all_bank_stats)
    write_csv(out / "04_三任务盲评四层结果明细.csv", all_eval_rows)
    (out / "04_三任务盲评四层结果明细.json").write_text(
        json.dumps({"eval_rows": all_eval_rows, "arm_irs": all_irs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(out / "05_单规则因果扰动验证.csv", pert_rows)
    write_csv(out / "06_challenges10项开发回归结果.csv", chal_rows)
    write_csv(out / "07_冻结留出验证集18项结果.csv", heldout_all_rows)
    (out / "07_冻结留出验证集18项结果.json").write_text(
        json.dumps({"frozen_cases_sha256": heldout_sha, "summary": heldout_summary, "rows": heldout_all_rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("=== R2 ARM-BLIND OFFLINE SUMMARY ===")
    print("Invariance controls:", {k: v["all_controls_passed"] for k, v in all_invariance.items()})
    print("Round-trip fidelity:", {k: {a: v[a]["fidelity_ok"] for a in ARMS} for k, v in all_fidelity.items()})
    print("Single-rule perturbation passed:", sum(r["causal_check_passed"] for r in pert_rows), "/", len(pert_rows))
    print("Challenges regression passed:", sum(r["pass"] for r in chal_rows), "/", len(chal_rows))
    print("Frozen Held-Out (N=18) via rendered SKILL.md:")
    for arm, info in heldout_summary.items():
        print(f"  {arm:10s}: {info['passed']:2d}/{info['total']} | {info['counts']}")
    print("Tokenizers:", sorted({r["tokenizer_kind"] for r in all_bank_stats}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
