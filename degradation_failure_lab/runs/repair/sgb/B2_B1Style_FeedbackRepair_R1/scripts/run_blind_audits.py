"""Stage VI Pre-execution Blind Defect Detection (Pass 1: Source+A only; Pass 2: Source+PublicInstruction+A).
Zero execution feedback, zero historical B repair, zero Oracle/test leakage.
"""
import csv
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from astra_client import OUT_DOC, R1_ROOT, call_astra  # noqa: E402

TASKS = ["b201", "b205", "b207", "b208", "b213", "b218", "b219"]

SYS_PROMPT = """You are an independent technical auditor auditing automated Anything2Skill extractions against the original source document.
CRITICAL RULES:
1. You have ZERO downstream execution traces, ZERO test cases, ZERO evaluator/Oracle outputs. Never speculate about hidden tests.
2. Classify each genuine extraction defect found in the provided original Skills (or completely omitted from all Skills in this chunk) using ONLY this closed defect taxonomy:
   D01: 作用范围扩张 (Scope over-generalization across versions/subjects/contexts)
   D02: 角色职责或权限越界 (Role/permission boundary violation, e.g. read-only turned editable)
   D03: 无依据增写或推断 (Unsupported extrapolation, fabricated constants/rules absent from source)
   D04: 条件、例外或前置要求遗漏 (Missing conditions, exceptions, or prerequisites)
   D05: 固定字符串、标签与输出格式失真 (Machine-readable literal string, greeting, label, or template distorted/translated)
   D06: 流程顺序或优先级错误 (Workflow ordering or rule precedence error)
   D07: 适用范围收窄或过度拦截 (Over-narrowing or false blocking where source allows proceeding)
   D08: 数值边界、版本或容差错误 (Numeric inequality boundary, version condition, or tolerance error)
   D09: 对象、字段或状态绑定错误 (Wrong mapping between object/field/status/action)
   D10: 互补规则或必要内容遗漏 (Missing complementary clause/alternative rule)
   D11: 规则冲突或版本混用 (Intra/cross-skill contradiction or mixed policy versions)
   D12: 参数、阈值或默认值遗漏 (Missing parameter name, numeric threshold, or default value)
   D13: 枚举、角色名称或别名丢失 (Missing/translated exact role name, role alias, enum token, or literal identifier)
   D14: 表格结构及关系破坏 (Table/structured matrix relationship broken during extraction)
   D15: 其他有证据支持的缺陷
3. Only report defects with explicit line-numbered evidence in the provided source document. Output valid JSON: {"defects": [{"defect_type": "Dxx", "skill_uuid": "uuid or OMITTED_NO_CARRIER", "skill_name": "...", "source_lines": "Lxx-Lyy", "source_quote": "short exact excerpt", "original_error_or_omission": "...", "proposed_source_fix": "...", "auto_detect_feature": "...", "confidence": "HIGH|MEDIUM|LOW"}]}."""


def numbered_source(path: pathlib.Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(f"L{i}: {ln}" for i, ln in enumerate(lines, start=1))


def load_skill_chunks(cid: str, chunk_size: int = 22):
    sdir = R1_ROOT / "A_Original_ReadOnly" / cid / "skills"
    items = []
    for p in sorted(sdir.rglob("SKILL.md")):
        items.append((p.parent.name, p.read_text(encoding="utf-8")))
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


def run_pass(mode: str, include_pub: bool):
    rows = []
    for cid in TASKS:
        diag = R1_ROOT / "diagnostics" / cid
        src_file = next(diag.glob("c*.md"))
        src_txt = numbered_source(src_file)
        pub_txt = (diag / "public_instruction.md").read_text(encoding="utf-8") if include_pub else ""
        chunks = load_skill_chunks(cid, chunk_size=16)
        for ch_idx, chunk in enumerate(chunks, start=1):
            chunk_id = f"{mode.lower()}_c{ch_idx:02d}_of_{len(chunks):02d}"
            sk_blob = "\n\n".join(f"=== SKILL {sid} ===\n{body}" for sid, body in chunk)
            parts = [f"Task code: {cid}\nSource file: {src_file.name}\n\n[SOURCE DOCUMENT WITH LINE NUMBERS]\n{src_txt}"]
            if include_pub:
                parts.append(f"\n[PUBLIC TASK SPECIFICATION]\n{pub_txt}")
            parts.append(f"\n[ORIGINAL A-GROUP SKILLS CHUNK {ch_idx}/{len(chunks)} ({len(chunk)} skills)]\n{sk_blob}")
            user_prompt = "\n".join(parts)
            res = call_astra(
                task_id=cid,
                stage=mode,
                isolation_mode="SOURCE_AND_PUB_ONLY" if include_pub else "SOURCE_AND_A_ONLY",
                chunk_id=chunk_id,
                system_prompt=SYS_PROMPT,
                user_prompt=user_prompt,
                max_completion_tokens=8192,
                expect_json=True,
            )
            for d_idx, d in enumerate(res["parsed"].get("defects", []), start=1):
                rows.append({
                    "task_code": cid,
                    "blind_pass": mode,
                    "chunk_id": chunk_id,
                    "candidate_idx": f"{cid}-{mode[:2]}-c{ch_idx}-{d_idx:02d}",
                    "defect_type": d.get("defect_type", "DU"),
                    "skill_uuid": d.get("skill_uuid", ""),
                    "skill_name": d.get("skill_name", ""),
                    "source_lines": d.get("source_lines", ""),
                    "source_quote": str(d.get("source_quote", ""))[:240],
                    "original_error_or_omission": str(d.get("original_error_or_omission", ""))[:300],
                    "proposed_source_fix": str(d.get("proposed_source_fix", ""))[:300],
                    "auto_detect_feature": str(d.get("auto_detect_feature", ""))[:200],
                    "confidence": d.get("confidence", "MEDIUM"),
                })
        print(f"Finished {mode} for {cid}: total rows so far = {len(rows)}", flush=True)
    return rows


def main():
    r1 = run_pass("BLIND_PASS1_SOURCE_ONLY", include_pub=False)
    r2 = run_pass("BLIND_PASS2_WITH_PUB_DESC", include_pub=True)
    all_rows = r1 + r2
    out_csv = OUT_DOC / "08_执行前盲审缺陷检测结果.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print(f"Wrote {len(all_rows)} blind detections (Pass1={len(r1)}, Pass2={len(r2)}) -> {out_csv}")


if __name__ == "__main__":
    main()
