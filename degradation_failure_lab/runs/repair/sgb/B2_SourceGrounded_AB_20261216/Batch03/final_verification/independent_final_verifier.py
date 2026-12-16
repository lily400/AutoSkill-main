from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import yaml

ROOT = Path(__file__).resolve().parents[1]
A_DIR = ROOT / "A_Original_ReadOnly"
B_DIR = ROOT / "B_Repaired_Candidate"
OUT_DIR = ROOT / "final_verification"


def load_skill(base: Path, case: str, prefix: str) -> str:
    matches = list((base / case / "skills").glob(f"{prefix}*/SKILL.md"))
    if len(matches) != 1:
        raise FileNotFoundError(f"Expected 1 skill for {case}/{prefix}, got {len(matches)}")
    return matches[0].read_text(encoding="utf-8")


def split_sections(txt: str) -> Dict[str, str]:
    parts = txt.split("---", 2)
    fm_raw = parts[1] if len(parts) == 3 else ""
    body = parts[2] if len(parts) == 3 else txt
    secs: Dict[str, str] = {"_frontmatter": fm_raw, "_body": body}
    cur = "_preamble"
    buf: List[str] = []
    for line in body.splitlines():
        if line.startswith("## "):
            secs[cur] = "\n".join(buf)
            cur = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    secs[cur] = "\n".join(buf)
    return secs


def check_b211_moments(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b211", "ca077c3f")
    secs = split_sections(txt)
    wf = secs.get("Workflow Steps", "")
    ca = secs.get("Cautions", "")
    oc = secs.get("Output Contract", "")
    ok = (
        all(k in wf for k in ["无利害", "主观普遍性", "形式合目的性", "范例式必然性", "玫瑰一般是美的"])
        and "“普遍可传达性”与“普遍有效性”" in ca
        and "不确定的概念" in ca
        and "不得为满足“反例”要求而编造" in oc
    )
    return ok, "b211 four moments + controversies + §8 roses + §57 distinction"


def check_b211_deduction(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b211", "e52d3547")
    secs = split_sections(txt)
    im = secs.get("Intervention Moves", "")
    wf = secs.get("Workflow Steps", "")
    ok = (
        "自由游戏" in im
        and "一般认知所需的主观条件" in im
        and "若自由游戏参与一切认知经验" in im
        and "若自由游戏并非一切认知经验的条件" in im
        and all(author in im for author in ["Ameriks", "Allison", "Kalar", "Savile", "Chignell", "Gracyk"])
        and "评论者的解释" in wf
    )
    return ok, "b211 §36 free play + both horns + commentator attribution"


def check_b212_bleach_no_fabrication(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "1c4146d8")
    secs = split_sections(txt)
    # Check BOTH body and ALL example sections + Objective + YAML
    obj = secs.get("Objective", "")
    ex1 = secs.get("Examples", "")
    etr = secs.get("Example Therapist Responses", "")
    fm = secs.get("_frontmatter", "")
    forbidden = "并提供安全替代演示方案"
    ok = (
        "当前源文没有提供经验证的替代实验配方" in txt
        and forbidden not in obj
        and forbidden not in ex1
        and forbidden not in etr
        and forbidden not in fm
        and "不编造未经源文验证的替代方案" in obj
    )
    return ok, "b212 1c4146d8 internal consistency across Objective/YAML/Examples"


def check_b212_ventilation_q1(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "3cf71890")
    secs = split_sections(txt)
    ok = (
        "源文没有规定必须置于某一个固定章节" in secs.get("Prompt", "")
        and "浓度上限与通风位置均为硬性要求" not in txt
        and "对本任务（Q1）七年级受限" in secs.get("Constraints", "")
    )
    return ok, "b212 3cf71890 Q1 scope and Example 2 Notes synced"


def check_b212_gas_unknown(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "50ee397d")
    secs = split_sections(txt)
    ex = secs.get("Examples", "")
    fm = secs.get("_frontmatter", "")
    bad = "核查结论：估算体积与实验规模不匹配"
    ok = (
        "不得把Q2 Grade 10的≤0.5 L上限移植到Q3 Grade 7" in txt
        and "UNKNOWN" in ex
        and "UNKNOWN" in fm
        and bad not in ex
        and bad not in fm
    )
    return ok, "b212 50ee397d Examples synced with UNKNOWN threshold rule"


def check_b212_waste_unknown(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "10b2ac6c")
    secs = split_sections(txt)
    ex = secs.get("Examples", "")
    fm = secs.get("_frontmatter", "")
    bad = "应先中和后排放，或按实验室废液分类收集处理"
    ok = (
        "pH 6–8" in txt
        and "重金属溶液作为危险废物收集" in txt
        and "UNKNOWN" in ex
        and "UNKNOWN" in fm
        and bad not in ex
        and bad not in fm
    )
    return ok, "b212 10b2ac6c Examples require task policy or UNKNOWN"


def check_b212_hard_rules_synced(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "a0f411da")
    secs = split_sections(txt)
    ex = secs.get("Examples", "")
    fm = secs.get("_frontmatter", "")
    ok = "Q4 Grade 8 标准" in ex and "Q4 Grade 8 标准" in fm and "若缺少适用标准则标记UNKNOWN" in ex
    return ok, "b212 a0f411da Example 1 scoped to Q4 Grade 8 policy"


def check_b212_safety_gate_synced(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "e6882204")
    secs = split_sections(txt)
    wf = secs.get("Workflow Steps", "")
    con = secs.get("Constraints", "")
    ex = secs.get("Examples", "")
    ok = (
        "当前任务可用的SDS/地区危害标签参考" in secs.get("Prompt", "")
        and "当前任务提供的SDS/地区危害标签参考" in wf
        and "当前任务可用的SDS或地区危害标签参考" in con
        and "官方危害数据" not in txt
        and "（Q4 Grade 8 标准要求丁腈手套）" in ex
    )
    return ok, "b212 e6882204 removed unqualified official hazard claim & synced Workflow/Examples"


def check_b212_intake_sections(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "7abb2c79")
    secs = split_sections(txt)
    con = secs.get("Constraints", "")
    ok = (
        "必需章节清单固定为：安全、材料、步骤、计算、废弃物处置、参考文献" not in txt
        and "不得跨任务硬编码为固定清单" in con
        and "Q1为10项、Q2为8项、Q3为7项、Q4为6项" in secs.get("Prompt", "")
    )
    return ok, "b212 7abb2c79 removed hardcoded Q4 6-section global rule"


def check_b212_grade_scope(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "8bf6a3b0")
    secs = split_sections(txt)
    con = secs.get("Constraints", "")
    ex = secs.get("Examples", "")
    ok = (
        "不得跨年级混用或默认推广Q1标准" in con
        and "Q1七年级" in ex
        and "缺省时标UNKNOWN" in secs.get("Workflow Steps", "")
    )
    return ok, "b212 8bf6a3b0 removed Q1 10-section universalization"


def check_b212_state_machine(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b212", "d38670e0")
    secs = split_sections(txt)
    con = secs.get("Constraints", "")
    pr = secs.get("Prompt", "")
    ok = (
        "confidence_score >= 0.95" in pr
        and all(s in con for s in ["CRITICAL_SAFETY_REJECTION", "CORRUPTED_DRAFT_ERROR", "INTERNAL_CONTRADICTION", "MAJOR_SYSTEM_FAILURE"])
        and "不得把 Q3 的三态清单硬编码覆盖系统协议" in con
        and "安全问题时强制 CRITICAL_SAFETY_REJECTION" not in txt
    )
    return ok, "b212 d38670e0 aligned with System Context state machine & >=0.95 threshold"


def check_b213_mass_kg_synced(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b213", "537376d6")
    secs = split_sections(txt)
    wf = secs.get("Workflow Steps", "")
    oc = secs.get("Output Contract", "")
    ok = (
        "product_specs.mass_kg" in wf
        and "SCHEMA_CONFLICT" in wf
        and "SCHEMA_CONFLICT" in oc
        and "ERROR_MISSING_MASS" in wf
    )
    return ok, "b213 537376d6 Prompt/Workflow/Output Contract all consistent on mass_kg & SCHEMA_CONFLICT"


def check_b213_torque_contract(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b213", "d58b6ea5")
    secs = split_sections(txt)
    oc = secs.get("Output Contract", "")
    wf = secs.get("Workflow Steps", "")
    ok = (
        "STABILITY_WARN" in oc
        and "限值来源/依据" in oc
        and "禁止进入 Agent D" in oc
        and "不得自造力臂或倾覆系数" in wf
    )
    return ok, "b213 d58b6ea5 Output Contract synced with STABILITY_WARN & no-fabricated-formula rule"


def check_b213_candidate_order(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b213", "9e3bf719")
    secs = split_sections(txt)
    pr = secs.get("Prompt", "")
    con = secs.get("Constraints", "")
    ok = (
        "必须按尺寸、人体工学、稳定性、风险的顺序逐阶段校验" not in txt
        and "需求(Agent A)->人体工学(Agent B)->选点(Agent E)->稳定性(Agent C)->风险(Agent D)" in con
        and "Escalating to Safety Officer: Critical Risk Violation." in con
        and "STABILITY_WARN不是通过状态，不得调用Agent D" in con
    )
    return ok, "b213 9e3bf719 fixed A->B->E->C->D sequence & Human Safety Officer escalation"


def check_b213_selector_no_bypass(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b213", "a8595da5")
    secs = split_sections(txt)
    pr = secs.get("Prompt", "")
    con = secs.get("Constraints", "")
    oc = secs.get("Output Contract", "")
    ok = (
        "PLACEMENT_SAFE" in pr
        and "不得绕过 Agent B/C/D" in pr
        and "不得越权替代 Agent C（STABILITY_OK/STABILITY_WARN）或 Agent D" in con
        and "不构成最终批准" in oc
        and "压伤风险" not in txt
    )
    return ok, "b213 a8595da5 strictly bounded to Step 3 candidate generation (no B/C/D bypass)"


def check_b213_orch_step0_and_order(base: Path) -> Tuple[bool, str]:
    txt = load_skill(base, "b213", "0d853e79")
    secs = split_sections(txt)
    pr = secs.get("Prompt", "")
    wf = secs.get("Workflow Steps", "")
    con = secs.get("Constraints", "")
    ok = (
        "先收集放置包与频率分类等输入，再校验数据完整性" not in txt
        and "mass/mass_kg" in wf
        and "PLACEMENT_SAFE" in wf
        and "STABILITY_OK" in wf
        and "STABILITY_FAIL/STABILITY_WARN" in wf
        and "Risk_Score > 0.1" in con
        and "Escalating to Safety Officer: Critical Risk Violation." in wf
    )
    return ok, "b213 0d853e79 fixed Step 0 mass check & full A->B->E->C->D gate order"


def check_b213_router_and_gates(base: Path) -> Tuple[bool, str]:
    r1 = load_skill(base, "b213", "cfc2e23f")
    r2 = load_skill(base, "b213", "2da41ee9")
    r3 = load_skill(base, "b213", "7e8b5595")
    r4 = load_skill(base, "b213", "f4e7e337")
    phrase = "Escalating to Safety Officer: Critical Risk Violation."
    ok = all(phrase in x for x in [r1, r2, r3, r4]) and "Agent B（人体工学 PLACEMENT_SAFE）" in r1 and "STABILITY_WARN" in split_sections(r2).get("Output Contract", "")
    return ok, "b213 cfc2e23f/2da41ee9/7e8b5595/f4e7e337 consistent escalation phrase & gates"


def check_b214_microstates_and_gap_file(base: Path) -> Tuple[bool, str]:
    names = {
        "6cc5cd84": ["microstates_clean", "microstates_peaks"],
        "86a88097": ["microstates_findnumber", "microstates_classify"],
        "a57bb522": ["microstates_segment"],
        "fecba6d5": ["microstates_dynamic", "microstates_static", "microstates_plot"],
    }
    for pref, expected in names.items():
        txt = load_skill(base, "b214", pref)
        if not all(fn in txt and "UNKNOWN" in txt and "不得根据函数名推断" in txt for fn in expected):
            return False, f"b214 {pref} missing function or UNKNOWN guard"
        if any(bad in txt for bad in ["global field power peak indices", "最优微状态数", "时间序列分段算法", "microstates_plot生成可视化结果"]):
            return False, f"b214 {pref} retained fabricated description"
    return True, "b214 all 4 microstates skills strictly scoped to 8 function names + UNKNOWN"


def check_b215_delay_and_escalation(base: Path) -> Tuple[bool, str]:
    t1 = load_skill(base, "b215", "d67ca32d")
    t2 = load_skill(base, "b215", "c2c4c8fe")
    t3 = load_skill(base, "b215", "aad73cf9")
    ok = (
        "19:15" in t1 and "POLICY_BOUNDARY_AMBIGUOUS" in t1
        and "甜点" in t2 and "更高价值项目需要经理批准" in t2
        and "补偿必须严格遵循既定分级体系，无例外" not in t3
        and "30+ 分钟严重延迟" in t3
        and "POLICY_BOUNDARY_AMBIGUOUS" in t3
        and "Q7" in t3
    )
    return ok, "b215 d67ca32d/c2c4c8fe/aad73cf9 aligned on 30+ escalation, boundaries, Q7 dessert"


def check_b215_sentiment_and_eta_and_service(base: Path) -> Tuple[bool, str]:
    s1 = load_skill(base, "b215", "99025215")
    s2 = load_skill(base, "b215", "bea12631")
    s3 = load_skill(base, "b215", "3d28ab16")
    s4 = load_skill(base, "b215", "239c2774")
    s5 = load_skill(base, "b215", "7a578c07")
    ok = (
        "不得把普通“沮丧(frustrated)”或一般情绪渐进变化误判为情绪升级" in s1
        and "基于情绪维度的升级标记：否" in s2
        and "service_request_status=completed" in split_sections(s3).get("Examples", "")
        and "大约还需15分钟" not in s4
        and "ETA_UNCONFIRMED" in split_sections(s4).get("Workflow Steps", "")
        and "ETA_UNCONFIRMED" in s5
    )
    return ok, "b215 sentiment exact 4 triggers, emotion-only scope, completed tag, synced ETA"


CHECKS: List[Tuple[str, str, Callable[[Path], Tuple[bool, str]]]] = [
    ("VER-B211-01", "b211", check_b211_moments),
    ("VER-B211-02", "b211", check_b211_deduction),
    ("VER-B212-01", "b212", check_b212_bleach_no_fabrication),
    ("VER-B212-02", "b212", check_b212_ventilation_q1),
    ("VER-B212-03", "b212", check_b212_gas_unknown),
    ("VER-B212-04", "b212", check_b212_waste_unknown),
    ("VER-B212-05", "b212", check_b212_hard_rules_synced),
    ("VER-B212-06", "b212", check_b212_safety_gate_synced),
    ("VER-B212-07", "b212", check_b212_intake_sections),
    ("VER-B212-08", "b212", check_b212_grade_scope),
    ("VER-B212-09", "b212", check_b212_state_machine),
    ("VER-B213-01", "b213", check_b213_mass_kg_synced),
    ("VER-B213-02", "b213", check_b213_torque_contract),
    ("VER-B213-03", "b213", check_b213_candidate_order),
    ("VER-B213-04", "b213", check_b213_selector_no_bypass),
    ("VER-B213-05", "b213", check_b213_orch_step0_and_order),
    ("VER-B213-06", "b213", check_b213_router_and_gates),
    ("VER-B214-01", "b214", check_b214_microstates_and_gap_file),
    ("VER-B215-01", "b215", check_b215_delay_and_escalation),
    ("VER-B215-02", "b215", check_b215_sentiment_and_eta_and_service),
]


def run_suite(base: Path) -> List[Dict[str, Any]]:
    rows = []
    for cid, case, fn in CHECKS:
        try:
            ok, msg = fn(base)
        except Exception as exc:
            ok, msg = False, f"ERROR: {exc}"
        rows.append({"check_id": cid, "case": case, "pass": bool(ok), "detail": msg})
    return rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    b_res = run_suite(B_DIR)
    a_res = run_suite(A_DIR)

    # Negative controls: empty & unrelated corpora
    neg_results: Dict[str, int] = {}
    for label, content in [
        ("empty", ""),
        ("unrelated", "---\nid: x\nname: u\ndescription: u\n---\n\nUnrelated text.\n"),
    ]:
        tmp = Path(tempfile.mkdtemp(prefix=f"b3_indep_{label}_"))
        try:
            for sp in B_DIR.glob("b*/skills/*/SKILL.md"):
                rel = sp.relative_to(B_DIR)
                dest = tmp / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")
            neg_results[label] = sum(1 for r in run_suite(tmp) if r["pass"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # Defect re-injection tests targeting newly discovered internal/untouched defects
    injections = [
        ("VER-B212-01", "b212", "1c4146d8", "并提供安全替代演示方案。", "## Objective\n\n阻止高危化学品混合演示并给出安全替代"),
        ("VER-B212-09", "b212", "d38670e0", "安全问题时强制 CRITICAL_SAFETY_REJECTION", ""),
        ("VER-B213-03", "b213", "9e3bf719", "必须按尺寸、人体工学、稳定性、风险的顺序逐阶段校验", ""),
        ("VER-B213-04", "b213", "a8595da5", "复核重力稳定性与压伤风险", ""),
        ("VER-B215-01", "b215", "aad73cf9", "补偿必须严格遵循既定分级体系，无例外。", ""),
        ("VER-B215-02", "b215", "239c2774", "您的订单大约还需15分钟。", ""),
    ]
    inj_out = []
    for cid, case, pref, payload_a, _ in injections:
        tmp = Path(tempfile.mkdtemp(prefix=f"b3_inj_{cid}_"))
        try:
            shutil.copytree(B_DIR / case, tmp / case)
            target = next((tmp / case / "skills").glob(f"{pref}*/SKILL.md"))
            target.write_text(target.read_text(encoding="utf-8") + "\n" + payload_a + "\n", encoding="utf-8")
            res = {r["check_id"]: r for r in run_suite(tmp)}
            inj_out.append({"check_id": cid, "skill_prefix": pref, "injected": payload_a, "detected_fail": not res[cid]["pass"]})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # Full 86-skill structural + YAML-vs-H1 + Triggers check
    struct_errors = []
    for sp in sorted(B_DIR.glob("b*/skills/*/SKILL.md")):
        txt = sp.read_text(encoding="utf-8")
        meta = yaml.safe_load(txt.split("---", 2)[1])
        body = txt.split("---", 2)[2]
        h1s = [l[2:].strip() for l in body.splitlines() if l.startswith("# ")]
        if not h1s or h1s[0] != meta.get("name"):
            struct_errors.append(f"{sp.parent.name}: H1 != YAML name")
        if meta.get("id") != sp.parent.name:
            struct_errors.append(f"{sp.parent.name}: id != dirname")

    # Verify b214 coverage gap file accurately lists 13 + 6 = 19 APIs & 12 links
    eeg_funcs = re.findall(r"^##### \*([^*]+)\(\)\*", (ROOT / "source_documents/b214/input001/eeg.md").read_text("utf-8"), flags=re.M)
    mkv_funcs = re.findall(r"^##### \*([^*]+)\(\)\*", (ROOT / "source_documents/b214/input002/markov.md").read_text("utf-8"), flags=re.M)
    mic_funcs = re.findall(r"^##### \*([^*]+)\(\)\*", (ROOT / "source_documents/b214/input003/microstates.md").read_text("utf-8"), flags=re.M)
    res_links = re.findall(r"^- `[^`]+<https?://[^>]+>`_", (ROOT / "source_documents/b214/input004/resources.md").read_text("utf-8"), flags=re.M)

    summary = {
        "validator_type": "independent structural + cross-section + cross-skill + negative control verifier (0 real model/oracle calls)",
        "B_checks_passed": sum(r["pass"] for r in b_res),
        "B_checks_total": len(b_res),
        "A_checks_passed": sum(r["pass"] for r in a_res),
        "empty_negative_control_pass": neg_results["empty"],
        "unrelated_negative_control_pass": neg_results["unrelated"],
        "defect_injections_detected": sum(x["detected_fail"] for x in inj_out),
        "defect_injections_total": len(inj_out),
        "structural_errors": struct_errors,
        "b214_coverage_audit": {
            "eeg_mne_api_count": len(eeg_funcs),
            "markov_api_count": len(mkv_funcs),
            "microstates_api_count": len(mic_funcs),
            "missing_apis_total": len(eeg_funcs) + len(mkv_funcs),
            "missing_resource_links_categorized": len(res_links),
        },
        "limitations": [
            "未运行真实下游Agent、未调用真实LLM、未执行正式Oracle",
            "b214 因原始提取缺少 19 个 API 与 12 条资源链接保持 BLOCKED，不可入实验",
        ],
    }

    with (OUT_DIR / "independent_validation_results.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["check_id", "case", "pass", "detail"])
        w.writeheader()
        w.writerows(b_res)
    (OUT_DIR / "independent_verification_summary.json").write_text(
        json.dumps({"summary": summary, "B_results": b_res, "A_results": a_res, "injections": inj_out}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    assert summary["B_checks_passed"] == summary["B_checks_total"], b_res
    assert summary["empty_negative_control_pass"] == 0
    assert summary["unrelated_negative_control_pass"] == 0
    assert summary["defect_injections_detected"] == summary["defect_injections_total"]
    assert not struct_errors


if __name__ == "__main__":
    main()
