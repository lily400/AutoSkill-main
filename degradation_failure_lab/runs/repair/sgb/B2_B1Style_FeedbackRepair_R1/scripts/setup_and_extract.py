"""Initialize isolated A/B/C assets for B2_B1Style_FeedbackRepair_R1 and dump Stage-A diagnostic raw facts."""
import csv
import hashlib
import json
import pathlib
import shutil
import sqlite3
import xml.etree.ElementTree as ET

LAB = pathlib.Path(r"D:\AS\AutoSkill-main\degradation_failure_lab")
R1_ROOT = LAB / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1"
OUT_DOC = pathlib.Path(r"D:\ASdoc\B2_B1Style_FeedbackRepair_R1")
REPAIR_BASE = LAB / "runs/repair/sgb/B2_SourceGrounded_AB_20261216"
EVAL_BASE = LAB / "runs/eval/sgb"
GEN_BASE = LAB / "runs/gen/sgb"

TARGETS = [
    ("b201", "pydantic-task-005", "Batch01", "case201_b2", "b201d0r1", "B2_Batch01_Frozen_AB_VAPI_20261216", "code_doc"),
    ("b205", "archivist_commit_decider_007", "Batch01", "case205_b2", "b205d0", "B2_Batch01_b205_BudgetRelaxed_VAPI_20261216", "domain_knowledge_doc"),
    ("b207", "wall_setting_scheduler_002", "Batch02", "case207_b2", "b207d0", "B2_Batch02_4Tasks_Frozen_AB_VAPI_20261217", "domain_knowledge_doc"),
    ("b208", "acquisition_request_generator_004", "Batch02", "case208_b2", "b208d0", "B2_Batch02_4Tasks_Frozen_AB_VAPI_20261217", "domain_knowledge_doc"),
    ("b213", "cutoff_compliant_placement_decider_002", "Batch03", "case213_b2", "b213d0", "B2_Batch03_Frozen_AB_VAPI_20261216", "domain_knowledge_doc"),
    ("b218", "recipe_rewrite_validator_001", "Batch04", "case218_b2", "b218d0", "B2_Batch04_Frozen_AB_VAPI_20261216", "domain_knowledge_doc"),
    ("b219", "center_authority_lift_adjudicator_001", "Batch04", "case219_b2", "b219d0", "B2_Batch04_Frozen_AB_VAPI_20261216", "domain_knowledge_doc"),
]


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inv(root: pathlib.Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


def main():
    R1_ROOT.mkdir(parents=True, exist_ok=True)
    OUT_DOC.mkdir(parents=True, exist_ok=True)

    manifest = {"tasks": {}}
    diag_summary = {}

    for cid, tid, batch, cdir, rid, eval_dir, ttype in TARGETS:
        # 1. Verify A snapshot vs BatchXX A_Original_ReadOnly
        snap_skills = GEN_BASE / cdir / "clean/_snapshots" / rid / "skills"
        src_a = REPAIR_BASE / batch / "A_Original_ReadOnly" / cid
        src_b = REPAIR_BASE / batch / "B_Repaired_Candidate" / cid
        assert inv(snap_skills) == inv(src_a / "skills"), f"Snapshot mismatch for {cid}"

        dst_a = R1_ROOT / "A_Original_ReadOnly" / cid
        dst_b = R1_ROOT / "B_Historical_Repaired_ReadOnly" / cid
        dst_c = R1_ROOT / "C_Feedback_Repaired_SkillBank" / cid

        if not dst_a.exists():
            shutil.copytree(src_a, dst_a)
        if not dst_b.exists():
            shutil.copytree(src_b, dst_b)
        if not dst_c.exists():
            shutil.copytree(dst_a, dst_c)  # Strictly initialized from A!

        a_hashes = inv(dst_a / "skills")
        b_hashes = inv(dst_b / "skills")
        c_hashes = inv(dst_c / "skills")
        assert set(a_hashes) == set(b_hashes) == set(c_hashes)

        # 2. Record sources & public instruction
        ev_work = EVAL_BASE / eval_dir / "workspace"
        ev_run = ev_work / "downstream_runs" / tid / f"{cid}-ab"
        pub_inst = ev_work / "tasks/public" / tid / "instruction.md"
        src_doc_dir = REPAIR_BASE / batch / "source_documents" / cid
        src_docs = sorted(src_doc_dir.rglob("*.md"))
        assert len(src_docs) == 1, f"Expected 1 source doc for {cid}, got {len(src_docs)}"

        diag_dir = R1_ROOT / "diagnostics" / cid
        diag_dir.mkdir(parents=True, exist_ok=True)
        # Copy stage-A diagnostic references (public inst + source doc hashes + historical B diffs)
        shutil.copy2(pub_inst, diag_dir / "public_instruction.md")
        shutil.copy2(src_docs[0], diag_dir / src_docs[0].name)

        br = json.loads((ev_run / "batch_results.json").read_text(encoding="utf-8"))
        sc = json.loads((ev_run / "skill_use_contract.json").read_text(encoding="utf-8"))
        con = sqlite3.connect(ev_run / "budget.sqlite3")
        con.row_factory = sqlite3.Row
        attempts = [dict(r) for r in con.execute("SELECT * FROM attempts ORDER BY n")]
        con.close()

        trials_info = []
        by_lbl = {r["label"]: r for r in br["results"]}
        for lbl in sc["order"]:
            r = by_lbl[lbl]
            orc = r["oracle"]
            tr = orc["task_result"]
            su_files = list(ev_run.rglob(f"*{lbl.lower()}*/**/skill_usage.json"))
            su = json.loads(su_files[0].read_text(encoding="utf-8"))
            juns = list(ev_run.rglob(f"*{lbl.lower()}*/**/junit.xml"))
            aos = list(ev_run.rglob(f"*{lbl.lower()}*/**/agent_output.py"))
            ao_text = aos[0].read_text(encoding="utf-8") if aos else ""
            if aos:
                shutil.copy2(aos[0], diag_dir / f"{lbl}_agent_output.py")
            tree = ET.parse(juns[0])
            case_outcomes = []
            for idx, tc_el in enumerate(tree.findall(".//testcase"), start=1):
                fail = tc_el.find("failure")
                err = tc_el.find("error")
                msg = ""
                passed = True
                if fail is not None:
                    passed = False
                    msg = (fail.get("message") or fail.text or "").strip().replace("\n", " | ")
                elif err is not None:
                    passed = False
                    msg = (err.get("message") or err.text or "").strip().replace("\n", " | ")
                case_outcomes.append({
                    "case_index": idx,
                    "test_name": tc_el.get("name"),
                    "passed": passed,
                    "failure_msg": msg[:350],
                })
            arm_att = [a for a in attempts if a["arm"] == lbl]
            trials_info.append({
                "label": lbl,
                "arm": "A" if lbl.endswith("A") else "B",
                "condition": r["condition"],
                "passed": tr["passed"],
                "tests": tr["tests"],
                "task_success": r["task_success"],
                "delivery_status": su["status"],
                "delivered_skills": su["counts"]["full_body_in_successful_model_request"],
                "expected_skills": su["expected_skill_count"],
                "requests": len(arm_att),
                "cases": case_outcomes,
            })

        diag_summary[cid] = {
            "task_id": tid,
            "batch": batch,
            "task_type": ttype,
            "source_doc": str(src_docs[0]),
            "source_sha256": sha(src_docs[0]),
            "public_instruction": str(pub_inst),
            "public_instruction_sha256": sha(pub_inst),
            "eval_run": str(ev_run),
            "supplied_skill_count": len(sc["provided_skill_ids"]),
            "supplied_skill_ids": sc["provided_skill_ids"],
            "trials": trials_info,
        }

        b_changed = sorted({p.split("/")[0] for p in a_hashes if a_hashes[p] != b_hashes[p]})
        manifest["tasks"][cid] = {
            "task_id": tid,
            "batch": batch,
            "run_id": rid,
            "task_type": ttype,
            "total_skills": len(a_hashes),
            "b_modified_skills": b_changed,
            "source_doc_path": str(src_docs[0]),
            "source_doc_sha256": sha(src_docs[0]),
            "a_hashes": a_hashes,
            "b_hashes": b_hashes,
            "c_init_hashes": c_hashes,
        }
        print(f"{cid}: A==C:{a_hashes==c_hashes} total={len(a_hashes)} supplied={len(sc['provided_skill_ids'])} B_mod={len(b_changed)} trials={len(trials_info)}")

    (R1_ROOT / "baseline_hashes.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (R1_ROOT / "diagnostics/stage_a_summary.json").write_text(json.dumps(diag_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("DONE setup_and_extract")


if __name__ == "__main__":
    main()
