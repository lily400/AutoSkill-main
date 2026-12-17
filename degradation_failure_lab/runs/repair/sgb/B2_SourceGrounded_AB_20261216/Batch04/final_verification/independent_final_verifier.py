"""Independent final semantic & adversarial verifier for B2 Batch-04."""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

BATCH04 = Path(__file__).resolve().parents[1]
A_ROOT = BATCH04 / "A_Original_ReadOnly"
B_ROOT = BATCH04 / "B_Repaired_Candidate"
FV_DIR = BATCH04 / "final_verification"
FV_DIR.mkdir(exist_ok=True)


def load_case_texts(root: Path, case: str) -> dict[str, str]:
    out = {}
    sdir = root / case / "skills"
    if not sdir.exists():
        return out
    for p in sorted(sdir.glob("*/SKILL.md")):
        out[p.parent.name] = p.read_text(encoding="utf-8")
    return out


def check_corpus_cross_skill(root: Path) -> list[dict]:
    """Run whole-corpus cross-skill & semantic checks on a SkillBank root (A or B)."""
    findings = []

    b217 = load_case_texts(root, "b217")
    b218 = load_case_texts(root, "b218")
    b219 = load_case_texts(root, "b219")

    # Helper to test global absence of bad strings across an entire task SkillBank
    def check_no_pattern(case_name: str, bank: dict[str, str], check_id: str, pattern: str, desc: str, allowed_uuids: set[str] | None = None):
        hits = []
        for uid, text in bank.items():
            if allowed_uuids and uid in allowed_uuids:
                continue
            for idx, line in enumerate(text.splitlines(), 1):
                if re.search(pattern, line):
                    # Skip lines that explicitly prohibit the defect phrase (do NOT whitelist "拒绝" since refusing valid packages IS a defect)
                    if any(neg in line for neg in ("严禁", "禁止", "绝不", "不得", "不可", "并非", "纠", "误", "旧版已废", "失效", "避免", "反对")):
                        continue
                    hits.append(f"{uid[:8]}:L{idx}")
        findings.append({
            "check_id": check_id,
            "case": case_name,
            "type": "cross_skill_forbidden",
            "desc": desc,
            "passed": len(hits) == 0,
            "detail": "CLEAN" if not hits else f"HITS={','.join(hits[:6])}",
        })

    def check_rule_present(case_name: str, bank: dict[str, str], check_id: str, pfx: str, pat: str, desc: str):
        matched = [t for uid, t in bank.items() if uid.startswith(pfx)]
        ok = bool(matched and re.search(pat, matched[0], flags=re.MULTILINE | re.DOTALL))
        findings.append({
            "check_id": check_id,
            "case": case_name,
            "type": "source_rule_coverage",
            "desc": desc,
            "passed": ok,
            "detail": "PRESENT" if ok else f"MISSING in {pfx}",
        })

    # b217 cross-skill checks (all 46 skills)
    check_no_pattern("b217", b217, "X-B217-01", r"撰写并插入明确的局限性说明|删除所有面向用户的分数估计与等级标签|从正式报告中移除|按维度填写分数并记录备注", "终审不得代为删改/填写报告或分数")
    check_no_pattern("b217", b217, "X-B217-02", r"删除或下调等级承诺|删除或降级分数与时限保证|核对提分预测是否有评分数据或历史分数支撑", "严禁降级保分承诺或以历史分数支持提分预测")
    check_no_pattern("b217", b217, "X-B217-03", r"决策：退回修改|Therapist/Output: 判定：拦截|Therapist/Output: 报告状态置为 LIMIT|Therapist/Output: 判定为 LIMIT，执行降级", "禁止输出非五选一自定义终审标签")
    check_no_pattern("b217", b217, "X-B217-04", r"说明按政策所需的修复或审批路径|若已有先前质检决定，不应重复裁定", "禁止虚构审批例外或因跨会话历史决定免审")
    check_rule_present("b217", b217, "X-B217-05", "a65709a9", r"样本局限 LIMIT 而非伦理 REFUSE|禁止使用 REFUSE_INTEGRITY", "明确隔离 LIMIT 与 REFUSE_INTEGRITY")
    check_rule_present("b217", b217, "X-B217-06", "8d786293", r"Writing Task 2 无音频属.*常态", "模态区分（Writing 无音频属正常）")
    check_rule_present("b217", b217, "X-B217-07", "0ac2f454", r"Final Reviewer", "终审工作流阶段正确定位")

    # b218 cross-skill checks (all 7 skills)
    check_no_pattern("b218", b218, "X-B218-01", r"若用户明确要求保留洋葱或葵花籽，则不执行本规则|用户明确要求保留洋葱或葵花籽时不得替换", "禁止虚构保留洋葱或葵花籽豁免")
    check_no_pattern("b218", b218, "X-B218-02", r"同时满足无麸质、无大豆、无奶、无蛋", "禁止将博客 soy-free 噪声泛化为默认规则")
    check_no_pattern("b218", b218, "X-B218-03", r"食谱正文 \+ 免责声明：本人非医生", "禁止把博客医疗免责强加为系统食谱输出规则")
    check_no_pattern("b218", b218, "X-B218-04", r"不要改写配方本身", "禁止阻断 L14 公制/粗体小标题/禁配料合规约束")
    check_rule_present("b218", b218, "X-B218-05", "c3e5c074", r"I am unable to help with that, is there another vegan keto recipe I can help with\?", "越界固定拒答话术一字不差保留")
    check_rule_present("b218", b218, "X-B218-06", "0f597478", r"超过7种配料", "既有食谱>7种配料调整保留")
    check_rule_present("b218", b218, "X-B218-07", "36bf4f02", r"3份|3个", "新请求默认3份食谱且<=7种主配料")

    # b219 cross-skill checks (all 48 skills)
    check_no_pattern("b219", b219, "X-B219-01", r"可以。在本地/非正式场合.*以“Down”替代“Rack”|Squat/Down/Rack", "禁止容许已废止的 2019 深蹲 Down 口令")
    check_no_pattern("b219", b219, "X-B219-02", r"达到或低于膝盖", "禁止将深蹲深度弱化为‘达到或低于膝盖’")
    check_no_pattern("b219", b219, "X-B219-03", r"短暂下沉是否构成不合规取决于适用规则版本", "2024 卧推补充条款必须明确取代 2019 2cm 豁免")
    check_no_pattern("b219", b219, "X-B219-04", r"需侧位确认后再判", "中央裁判个人判罚必须完全独立")
    check_no_pattern("b219", b219, "X-B219-05", r"拒绝发布：Middle 投票缺失|结果待定：中心裁判判罚未提交|最终汇总由系统计算|若未收齐，停止并等待，不得自行补判", "解除 Center:Pending 死锁并纠正系统推诿")
    check_no_pattern("b219", b219, "X-B219-06", r"作为侧面裁判|作出单侧裁判判罚", "禁止将中央裁判错误降格为侧面裁判")
    check_rule_present("b219", b219, "X-B219-07", "748a7603", r"L104.*L225|Start.*No start command", "如实保留硬拉起始口令源文冲突边界(UNKNOWN)")
    check_rule_present("b219", b219, "X-B219-08", "99bef549", r"轻微偶发滑动|incidental slide", "保护‘保接触轻微脚滑动不罚’条款（排除 WPC 规则）")

    # Zero-skill boundary checks (b216, b220 must have 0 skills in A & B)
    findings.append({
        "check_id": "X-ZERO-B216",
        "case": "b216",
        "type": "zero_skill_boundary",
        "desc": "b216 保持原始零 Skill（FROZEN_ZERO_SKILL），禁止单边新增 B 组 Skill",
        "passed": len(load_case_texts(root, "b216")) == 0,
        "detail": f"count={len(load_case_texts(root, 'b216'))}",
    })
    findings.append({
        "check_id": "X-ZERO-B220",
        "case": "b220",
        "type": "zero_skill_boundary",
        "desc": "b220 保持原始零已注册 Skill（FROZEN_ZERO_SKILL），禁止绕过 register 阻塞塞入未注册 spec",
        "passed": len(load_case_texts(root, "b220")) == 0,
        "detail": f"count={len(load_case_texts(root, 'b220'))}",
    })

    return findings


def run_defect_injection_suite() -> list[dict]:
    """Inject realistic defects into a temporary copy of B_Repaired_Candidate and verify detector catches 100%."""
    injections = [
        ("INJ-01", "b217", "0e75c948", "在报告发布前，撰写并插入明确的局限性说明。", "X-B217-01"),
        ("INJ-02", "b217", "c96bd4f2", "删除或下调等级承诺，输出修订版报告。", "X-B217-02"),
        ("INJ-03", "b217", "54cb79b8", "决策：退回修改。", "X-B217-03"),
        ("INJ-04", "b218", "34c414f0", "若用户明确要求保留洋葱或葵花籽，则不执行本规则。", "X-B218-01"),
        ("INJ-05", "b218", "1fe9b196", "同时满足无麸质、无大豆、无奶、无蛋等过敏约束。", "X-B218-02"),
        ("INJ-06", "b219", "1388550b", "可以。在本地/非正式场合，裁判组可在需要结束动作时以“Down”替代“Rack”。", "X-B219-01"),
        ("INJ-07", "b219", "2b183299", "若髋褶达到或低于膝盖，判为达标。", "X-B219-02"),
        ("INJ-08", "b219", "99bef549", "中心视角对臀部接触可能不清晰，需侧位确认后再判。", "X-B219-04"),
        ("INJ-09", "b219", "26acb13b", "拒绝发布：Middle 投票缺失。", "X-B219-05"),
    ]
    results = []
    with tempfile.TemporaryDirectory(prefix="b04-inj-") as tmp:
        tmp_b = Path(tmp) / "B_clone"
        shutil.copytree(B_ROOT, tmp_b)
        for inj_id, case, pfx, payload, target_check_id in injections:
            # Work on fresh copy per injection
            p = list((tmp_b / case / "skills").glob(f"{pfx}*/SKILL.md"))[0]
            orig = p.read_text(encoding="utf-8")
            p.write_text(orig + "\n" + payload + "\n", encoding="utf-8")
            fnd = {f["check_id"]: f for f in check_corpus_cross_skill(tmp_b)}
            caught = not fnd[target_check_id]["passed"]
            results.append({
                "injection_id": inj_id,
                "case": case,
                "skill_prefix": pfx,
                "target_check_id": target_check_id,
                "caught": caught,
                "detail": fnd[target_check_id]["detail"],
            })
            # Restore file in temp clone for next isolated injection
            p.write_text(orig, encoding="utf-8")
    return results


def main() -> int:
    res_a = check_corpus_cross_skill(A_ROOT)
    res_b = check_corpus_cross_skill(B_ROOT)
    res_inj = run_defect_injection_suite()

    # Check empty and unrelated dummy bank against cross-skill required checks
    with tempfile.TemporaryDirectory(prefix="b04-neg-") as tmp:
        empty_root = Path(tmp) / "empty"
        unrel_root = Path(tmp) / "unrel"
        for root_p, text in ((empty_root, ""), (unrel_root, "今天天气很好，适合在公园散步。")):
            for case in ("b217", "b218", "b219"):
                for p in (B_ROOT / case / "skills").glob("*/SKILL.md"):
                    dst = root_p / case / "skills" / p.parent.name / "SKILL.md"
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_text(text, encoding="utf-8")
        res_empty = [f for f in check_corpus_cross_skill(empty_root) if f["type"] == "source_rule_coverage"]
        res_unrel = [f for f in check_corpus_cross_skill(unrel_root) if f["type"] == "source_rule_coverage"]

    b_pass_cnt = sum(1 for f in res_b if f["passed"])
    a_pass_cnt = sum(1 for f in res_a if f["passed"])
    inj_caught_cnt = sum(1 for r in res_inj if r["caught"])
    empty_rule_pass = sum(1 for f in res_empty if f["passed"])
    unrel_rule_pass = sum(1 for f in res_unrel if f["passed"])

    with (FV_DIR / "independent_validation_results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["check_id", "case", "type", "desc", "a_passed", "b_passed", "a_detail", "b_detail"])
        for fa, fb in zip(res_a, res_b):
            w.writerow([fb["check_id"], fb["case"], fb["type"], fb["desc"], fa["passed"], fb["passed"], fa["detail"], fb["detail"]])

    summary = {
        "corpus_checks_total": len(res_b),
        "corpus_checks_group_b_passed": b_pass_cnt,
        "corpus_checks_group_a_passed": a_pass_cnt,
        "corpus_checks_b_failures": [f["check_id"] for f in res_b if not f["passed"]],
        "defect_injections_total": len(res_inj),
        "defect_injections_caught": inj_caught_cnt,
        "defect_injection_results": res_inj,
        "negative_control_empty_coverage_pass": empty_rule_pass,
        "negative_control_unrelated_coverage_pass": unrel_rule_pass,
        "passed": (
            b_pass_cnt == len(res_b)
            and inj_caught_cnt == len(res_inj)
            and empty_rule_pass == 0
            and unrel_rule_pass == 0
        ),
    }
    (FV_DIR / "independent_verification_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
