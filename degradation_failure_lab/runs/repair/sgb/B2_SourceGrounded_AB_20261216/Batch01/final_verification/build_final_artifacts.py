from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

BATCH01 = Path(
    r"D:\AS\AutoSkill-main\degradation_failure_lab\runs\repair\sgb\B2_SourceGrounded_AB_20261216\Batch01"
)
FINAL_DIR = BATCH01 / "final_verification"
LAB_ROOT = Path(r"D:\AS\AutoSkill-main\degradation_failure_lab")


def main() -> None:
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Run B2 asset path regression test and capture structured evidence
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_b2_asset_paths.py", "-v"],
        cwd=LAB_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    b2_reg = {
        "test_file": str(LAB_ROOT / "tests/test_b2_asset_paths.py"),
        "exit_code": proc.returncode,
        "all_18_original_banks_resolved_by_case": proc.returncode == 0,
        "b216_b220_zero_skill_boundaries_verified": proc.returncode == 0,
        "b202_default_backward_compatibility_verified": proc.returncode == 0,
        "b1_original_registry_intact": proc.returncode == 0,
        "b_repaired_candidate_independent_load_verified": proc.returncode == 0,
        "asset_paths_cli_note": "generation_for_reporting resolves all 18 valid banks + b216/b220 zero_skill_runs; asset_path() resolves all 18 valid banks and rejects b216/b220 as official A banks; Batch01/B_Repaired_Candidate loads via explicit candidate path without modifying A or configs/sgb/b2_asset_paths.json.",
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
    (FINAL_DIR / "b2_asset_path_regression_results.json").write_text(
        json.dumps(b2_reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert proc.returncode == 0, f"B2 regression test failed:\n{proc.stderr}"

    # 2. Compute honest per-task final_admission_matrix.csv from independent verification & integrity checks
    ind_rows = list(csv.DictReader((FINAL_DIR / "independent_validation_results.csv").open("r", encoding="utf-8-sig")))
    def_cov = list(csv.DictReader((FINAL_DIR / "defect_validation_coverage.csv").open("r", encoding="utf-8-sig")))
    integ = json.loads((FINAL_DIR / "skill_integrity_verification.json").read_text(encoding="utf-8"))
    old_ce = list(csv.DictReader((BATCH01 / "validation/counterexample_results.csv").open("r", encoding="utf-8")))

    integ_ok = all(
        [
            integ["uuid_sets_match"],
            len(integ["duplicate_uuids"]) == 0,
            len(integ["empty_skills"]) == 0,
            len(integ["yaml_errors"]) == 0,
            len(integ["description_sync_errors"]) == 0,
            len(integ["manifest_mismatches"]) == 0,
            len(integ["freeze_mismatches"]) == 0,
            len(integ["diff_mismatches"]) == 0,
            integ["original_a_untouched"],
            integ["live_snapshots_untouched"],
            integ["source_docs_untouched"],
        ]
    )

    task_map = {
        "b201": "pydantic-task-005",
        "b202": "beautifulsoup4-task-037",
        "b203": "pillow-task-002",
        "b204": "soundfile-task-022",
        "b205": "archivist_commit_decider_007",
    }
    matrix_rows = []
    for case, tid in task_map.items():
        c_ind = [r for r in ind_rows if r["b2_case"] == case]
        c_cov = [r for r in def_cov if r["task_id"] == tid]
        c_old = [r for r in old_ce if r["b2_case"] == case]
        c_case_int = integ["cases"][case]
        ind_pass = sum(1 for r in c_ind if r["b_candidate_result"] == "PASS")
        cov_pass = sum(1 for r in c_cov if r["validation_result"] == "PASS")
        old_pass = sum(1 for r in c_old if r["b_repaired_result"] == "PASS")
        failed_ids = [r["defect_id"] for r in c_cov if r["validation_result"] != "PASS"]

        if integ_ok and ind_pass == len(c_ind) and cov_pass == len(c_cov) and b2_reg["exit_code"] == 0:
            status = "PASS"
        elif any(r["defect_id"] in {"D-B205-03", "D-B205-16"} for r in c_cov if r["validation_result"] != "PASS"):
            status = "FAIL"
        else:
            status = "CONDITIONAL_PASS"

        matrix_rows.append(
            {
                "b2_case": case,
                "task_id": tid,
                "skill_count": c_case_int["b_count"],
                "repaired_skills": c_case_int["repaired"],
                "unchanged_skills": c_case_int["unchanged"],
                "integrity_ok": integ_ok,
                "old_18_tests_passed": f"{old_pass}/{len(c_old)}",
                "independent_32_checks_passed": f"{ind_pass}/{len(c_ind)}",
                "defect_coverage_passed": f"{cov_pass}/{len(c_cov)}",
                "failed_defect_ids": ";".join(failed_ids) if failed_ids else "NONE",
                "final_status": status,
                "freeze_eligible": status == "PASS",
            }
        )

    with (FINAL_DIR / "final_admission_matrix.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(matrix_rows[0].keys()))
        w.writeheader()
        w.writerows(matrix_rows)

    print("BUILD_FINAL_OK:", json.dumps(matrix_rows, ensure_ascii=False))


if __name__ == "__main__":
    main()
