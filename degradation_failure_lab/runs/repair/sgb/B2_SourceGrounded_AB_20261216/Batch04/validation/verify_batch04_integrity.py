"""Independent integrity verifier for B2 Batch-04 (b216-b220)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
import yaml

BATCH04 = Path(__file__).resolve().parents[1]
LAB = BATCH04.parents[4]
A_ROOT = BATCH04 / "A_Original_ReadOnly"
B_ROOT = BATCH04 / "B_Repaired_Candidate"
DIFF_DIR = BATCH04 / "repair_diffs"

SNAP_MAP = {
    "b216": LAB / "runs/gen/sgb/case216_b2/clean/_snapshots/b216d0",
    "b217": LAB / "runs/gen/sgb/case217_b2/clean/_snapshots/b217d0",
    "b218": LAB / "runs/gen/sgb/case218_b2/clean/_snapshots/b218d0",
    "b219": LAB / "runs/gen/sgb/case219_b2/clean/_snapshots/b219d0",
    "b220": LAB / "runs/gen/sgb/case220_b2/clean/_snapshots/b220d0",
}

EXPECTED_COUNTS = {"b216": 0, "b217": 46, "b218": 7, "b219": 48, "b220": 0}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_sections(text: str) -> dict[str, list[str]]:
    lines = text.splitlines()
    end_idx = lines.index("---", 1)
    sections: dict[str, list[str]] = {}
    cur = "__INTRO__"
    buf: list[str] = []
    for line in lines[end_idx + 1 :]:
        if line.startswith("## "):
            sections[cur] = buf
            cur = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    sections[cur] = buf
    return sections


def main() -> int:
    errors: list[str] = []
    summary = {
        "batch": "Batch04",
        "cases": list(EXPECTED_COUNTS.keys()),
        "total_a_skills": 0,
        "total_b_skills": 0,
        "modified_count": 0,
        "retained_count": 0,
        "zero_skill_cases": [],
        "source_docs_verified": 0,
        "yaml_checked": 0,
        "freeze_checked": 0,
        "errors": errors,
    }

    # 1. Source document integrity vs manifest
    src_manifest_path = BATCH04 / "manifests/source_documents_manifest.json"
    if not src_manifest_path.exists():
        errors.append("Missing manifests/source_documents_manifest.json")
    else:
        src_manifest = json.loads(src_manifest_path.read_text(encoding="utf-8"))
        for entry in src_manifest:
            rel = entry["path"]
            p = BATCH04 / rel
            if not p.exists():
                errors.append(f"Missing staged source doc: {rel}")
            else:
                if sha256_file(p) != entry["sha256"]:
                    errors.append(f"SHA256 mismatch for source doc {rel}")
                else:
                    summary["source_docs_verified"] += 1

    # 2. A vs Snapshot & A vs B parity & YAML/Freeze consistency
    for case, expected_n in EXPECTED_COUNTS.items():
        a_dir = A_ROOT / case / "skills"
        b_dir = B_ROOT / case / "skills"
        snap_dir = SNAP_MAP[case] / "skills"

        a_files = {p.parent.name: p for p in sorted(a_dir.glob("*/SKILL.md"))}
        b_files = {p.parent.name: p for p in sorted(b_dir.glob("*/SKILL.md"))}
        s_files = {p.parent.name: p for p in sorted(snap_dir.glob("*/SKILL.md"))} if snap_dir.exists() else {}

        summary["total_a_skills"] += len(a_files)
        summary["total_b_skills"] += len(b_files)

        if len(a_files) != expected_n:
            errors.append(f"{case} A count {len(a_files)} != {expected_n}")
        if set(a_files.keys()) != set(b_files.keys()):
            errors.append(f"{case} A vs B UUID mismatch")
        if set(a_files.keys()) != set(s_files.keys()):
            errors.append(f"{case} A vs Snapshot UUID mismatch")

        if expected_n == 0:
            summary["zero_skill_cases"].append(case)
            z_freeze = A_ROOT / case / "zero_skill_run_freeze.json"
            if not z_freeze.exists():
                errors.append(f"{case} missing zero_skill_run_freeze.json in A_Original_ReadOnly")
            continue

        # Check A vs snapshot byte equality
        for uid, ap in a_files.items():
            if uid not in s_files:
                errors.append(f"{case}/{uid} missing from snapshot dir!")
            elif sha256_file(ap) != sha256_file(s_files[uid]):
                errors.append(f"{case}/{uid} A_Original_ReadOnly diverged from snapshot!")

        # Compare A vs B & validate YAML on all B
        for uid, bp in b_files.items():
            a_sha = sha256_file(a_files[uid])
            b_sha = sha256_file(bp)
            diff_file = DIFF_DIR / f"{case}_{uid}.diff"
            if a_sha == b_sha:
                summary["retained_count"] += 1
                if diff_file.exists():
                    errors.append(f"Unexpected diff file for unchanged skill {case}/{uid}")
            else:
                summary["modified_count"] += 1
                if not diff_file.exists():
                    errors.append(f"Missing diff file for modified skill {case}/{uid}")

            # Parse YAML & check key invariants
            text = bp.read_text(encoding="utf-8")
            lines = text.splitlines()
            if not lines or lines[0] != "---":
                errors.append(f"{case}/{uid} missing YAML opening ---")
                continue
            try:
                end_idx = lines.index("---", 1)
                fm = yaml.safe_load("\n".join(lines[1:end_idx]))
            except Exception as exc:
                errors.append(f"{case}/{uid} YAML parse error: {exc}")
                continue
            if fm.get("id") != uid:
                errors.append(f"{case}/{uid} YAML id mismatch: {fm.get('id')}")
            secs = extract_sections(text)
            intro_nonempty = [l.strip() for l in secs.get("__INTRO__", []) if l.strip()]
            if len(intro_nonempty) < 2 or intro_nonempty[1] != fm.get("description"):
                errors.append(f"{case}/{uid} body intro != YAML description")
            trig_md = [l[2:].strip() for l in secs.get("Triggers", []) if l.startswith("- ")]
            if trig_md != (fm.get("triggers") or []):
                errors.append(f"{case}/{uid} ## Triggers != YAML triggers")
            for req in ("Prompt", "Constraints", "Output Contract"):
                if not [l for l in secs.get(req, []) if l.strip()]:
                    errors.append(f"{case}/{uid} missing non-empty ## {req}")
            summary["yaml_checked"] += 1

        # Verify freeze & manifest hashes in B
        b_case = B_ROOT / case
        sm_path = b_case / "skills_manifest.json"
        sf_path = b_case / "skill_freeze.json"
        sums_path = b_case / "SHA256SUMS.txt"
        for fp in (sm_path, sf_path, sums_path):
            if not fp.exists():
                errors.append(f"Missing {case}/{fp.name}")
                continue
        if sm_path.exists() and sf_path.exists():
            sm = json.loads(sm_path.read_text(encoding="utf-8"))
            sf = json.loads(sf_path.read_text(encoding="utf-8"))
            pkgs = sm.get("packages", {})
            for uid, bp in b_files.items():
                real_h = sha256_file(bp)
                if uid not in pkgs:
                    errors.append(f"{case}/{uid} missing from skills_manifest packages")
                else:
                    if pkgs[uid]["files"]["SKILL.md"] != real_h:
                        errors.append(f"{case}/{uid} skills_manifest files sha256 mismatch")
                    if "sha256" in pkgs[uid] and pkgs[uid]["sha256"] != real_h:
                        errors.append(f"{case}/{uid} skills_manifest sha256 mismatch")
                if sf.get("files", {}).get(f"{uid}/SKILL.md") != real_h:
                    errors.append(f"{case}/{uid} skill_freeze files sha256 mismatch")
            if sf.get("manifest_sha256") != sha256_file(sm_path):
                errors.append(f"{case} skill_freeze manifest_sha256 mismatch")
            if sums_path.exists():
                for line in sums_path.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    expected_h, rel_p = line.split("  ", 1)
                    target = b_case / rel_p
                    if not target.exists() or sha256_file(target) != expected_h:
                        errors.append(f"{case} SHA256SUMS mismatch for {rel_p}")
            summary["freeze_checked"] += 1

    summary["passed"] = len(errors) == 0
    out_path = BATCH04 / "validation/asset_integrity_verification.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
