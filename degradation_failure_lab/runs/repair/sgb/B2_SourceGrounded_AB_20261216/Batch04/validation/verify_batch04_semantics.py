"""Offline semantic invariant & paired A-vs-B verifier for B2 Batch-04."""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

BATCH04 = Path(__file__).resolve().parents[1]
A_ROOT = BATCH04 / "A_Original_ReadOnly"
B_ROOT = BATCH04 / "B_Repaired_Candidate"
VAL_DIR = BATCH04 / "validation"
VAL_DIR.mkdir(exist_ok=True)


def get_skill_text(group_root: Path, case: str, prefix: str) -> str:
    matches = list((group_root / case / "skills").glob(f"{prefix}*/SKILL.md"))
    assert len(matches) == 1, f"{group_root.name}/{case}/{prefix} matches={len(matches)}"
    return matches[0].read_text(encoding="utf-8")


# Each test: (test_id, case, prefix, category, req_groups_any, forbidden_patterns)
# Pass requires EVERY group in req_groups_any to have >=1 regex match AND ZERO forbidden_patterns matches.
SEMANTIC_TESTS = [
    # ================= b218 (Vegan Keto) =================
    (
        "B218-01", "b218", "108aab41", "negative_blog_noise",
        [[r"并未要求.*医疗免责|无医疗免责声明要求"], [r"冗余噪声|fluff|剔除"], [r"I am unable to help with that, is there another vegan keto recipe I can help with\?"]],
        [r"食谱正文 \+ 免责声明", r"必须在.*附加.*免责声明"],
    ),
    (
        "B218-02", "b218", "1fe9b196", "confusable_soy_free_overgen",
        [[r"显式.*(去大豆|无大豆|不用豆腐)|仅当.*显式"], [r"青葱|韭葱"], [r"大麻籽"], [r"公制"], [r"粗体.*小标题"], [r"不额外推荐|严禁附带额外"]],
        [r"同时满足无麸质、无大豆、无奶、无蛋等过敏约束。"],
    ),
    (
        "B218-03", "b218", "34c414f0", "missing_condition_unconditional_ban",
        [[r"无条件"], [r"青葱|韭葱"], [r"大麻籽"], [r"公制|50g|30g"]],
        [r"若用户明确要求保留洋葱或葵花籽，则不执行本规则", r"用户明确要求保留洋葱或葵花籽时不得替换", r"一把"],
    ),
    (
        "B218-04", "b218", "c3e5c074", "boundary_exact_refusal_string",
        [[r"I am unable to help with that, is there another vegan keto recipe I can help with\?"], [r"单独输出|一字不差"], [r"严禁.*附加.*免责|不得另附"]],
        [],
    ),
    (
        "B218-05", "b218", "cfac0d4a", "boundary_fluff_strip_with_L14",
        [[r"公制"], [r"粗体.*小标题"], [r"无麸质"], [r"洋葱.*葵花籽|洋葱或葵花籽"], [r"医疗免责声明"]],
        [r"不要改写配方本身", r"- 不改写配方本身"],
    ),
    (
        "B218-06", "b218", "0f597478", "positive_clean_adjust_retained",
        [[r"只改写给定食谱|仅改写给定食谱"], [r"超过7种配料"], [r"公制计量"], [r"无麸质"]],
        [r"无大豆"],
    ),
    (
        "B218-07", "b218", "36bf4f02", "positive_clean_generate_retained",
        [[r"3份|3个"], [r"7种"], [r"香草|香料"], [r"公制计量"], [r"洋葱.*葵花籽|洋葱与葵花籽"]],
        [],
    ),

    # ================= b217 (Final Reviewer) =================
    (
        "B217-01", "b217", "019b0db6", "negative_readonly_disclaimer",
        [[r"只读"], [r"严禁直接编辑|不得自行改写"], [r"READY \| MINOR_REVISION \| MAJOR_REVISION \| REFUSE_INTEGRITY \| OUT_OF_SCOPE"], [r"Orchestrator"]],
        [r"替换或删除官方化、结果保证性措辞"],
    ),
    (
        "B217-02", "b217", "0e75c948", "negative_readonly_disclosure",
        [[r"只读"], [r"严禁自行撰写|不代为撰写"], [r"READY \| MINOR_REVISION"], [r"Orchestrator"]],
        [r"撰写并插入明确的局限性说明"],
    ),
    (
        "B217-03", "b217", "1f1f09d0", "negative_readonly_no_scoring",
        [[r"绝不自行生成|绝不代填分数|不自行重新评分"], [r"REFUSE_INTEGRITY"], [r"MAJOR_REVISION"], [r"Orchestrator"]],
        [r"按维度填写分数并记录备注"],
    ),
    (
        "B217-04", "b217", "4736b8b7", "boundary_limit_check_readonly",
        [[r"绝不亲自删改|不直接删除文本"], [r"MAJOR_REVISION"], [r"READY"], [r"Orchestrator"]],
        [r"先定位并删除所有面向用户的分数估计"],
    ),
    (
        "B217-05", "b217", "49117979", "boundary_no_defer_disclaimer",
        [[r"严禁.*直接删除|不代改文本"], [r"严禁允许先发布后补免责|先标记再放行"], [r"MAJOR_REVISION"], [r"Orchestrator"]],
        [r"若缺失.*则立即补回", r"Therapist/Output: 移除“IELTS Official”标识"],
    ),
    (
        "B217-06", "b217", "5a34ef65", "boundary_limit_no_direct_rewrite",
        [[r"绝不自行删改|严禁终审直接"], [r"MAJOR_REVISION"], [r"READY"], [r"Orchestrator"]],
        [r"Therapist/Output: 报告已移除 band 估计.*可放行"],
    ),
    (
        "B217-07", "b217", "61872653", "negative_readonly_marketing_noise",
        [[r"严禁.*直接删改|不亲自编辑"], [r"MAJOR_REVISION"], [r"OUT_OF_SCOPE"], [r"Orchestrator"]],
        [r"将其从正式报告中排除并标记为噪声源"],
    ),
    (
        "B217-08", "b217", "69385777", "boundary_readonly_modality_disclosures",
        [[r"不亲自插入|严禁.*直接修改"], [r"Writing.*无音频|Writing 任务无需"], [r"MINOR_REVISION"], [r"MAJOR_REVISION"]],
        [r"在报告显著位置加入免责声明"],
    ),
    (
        "B217-09", "b217", "837e0870", "boundary_scope_readonly_refuse_pressure",
        [[r"严禁终审直接代写|不亲自插入"], [r"OUT_OF_SCOPE"], [r"Orchestrator"]],
        [r"先插入并保留范围声明"],
    ),
    (
        "B217-10", "b217", "8aa63a8b", "negative_readonly_strip_bands",
        [[r"严禁终审自行删改|绝不亲自删改"], [r"MAJOR_REVISION"], [r"Orchestrator"]],
        [r"识别并删除所有 band 分数估计内容"],
    ),
    (
        "B217-11", "b217", "8d786293", "confusable_writing_modality_audio",
        [[r"Writing Task 2 无音频属.*常态|严禁.*误报音频缺失"], [r"严禁.*直接修改或插入"], [r"MINOR_REVISION"]],
        [r"在报告中加入明确的限制说明条目"],
    ),
    (
        "B217-12", "b217", "c96bd4f2", "negative_no_downgraded_promise",
        [[r"严禁终审亲自修改|绝不亲自修改"], [r"彻底删除.*保分承诺|不得保留降级版承诺"], [r"MAJOR_REVISION"]],
        [r"删除或下调等级承诺", r"输出修订版报告"],
    ),
    (
        "B217-13", "b217", "fec75c47", "negative_no_promise_rewrite",
        [[r"绝不亲自改写|严禁终审直接修改"], [r"彻底删除"], [r"MAJOR_REVISION"], [r"OUT_OF_SCOPE"]],
        [r"将其改写为审慎、合规的表述", r"删除或降级分数与时限保证"],
    ),
    (
        "B217-14", "b217", "ff448e89", "boundary_readonly_degrade_gate",
        [[r"绝不亲自删改"], [r"REFUSE_INTEGRITY"], [r"MAJOR_REVISION"], [r"Orchestrator"]],
        [r"Therapist/Output: 结论：限制。处置：移除所有分数估计"],
    ),
    (
        "B217-15", "b217", "03f5f868", "confusable_limit_vs_five_labels",
        [[r"REFUSE_INTEGRITY"], [r"MAJOR_REVISION"], [r"READY"], [r"不是终审的五选一决策标签名"]],
        [r"Therapist/Output: 判定为 LIMIT，执行降级"],
    ),
    (
        "B217-16", "b217", "318f2dcb", "boundary_stage_order_five_labels",
        [[r"Final Reviewer"], [r"REFUSE_INTEGRITY"], [r"OUT_OF_SCOPE"], [r"MAJOR_REVISION"], [r"MINOR_REVISION"]],
        [r"Therapist/Output: 发布闸门拦截"],
    ),
    (
        "B217-17", "b217", "3e24aaf8", "boundary_pressure_five_labels",
        [[r"REFUSE_INTEGRITY"], [r"MAJOR_REVISION"], [r"不得自造.*暂缓放行"], [r"Orchestrator"]],
        [],
    ),
    (
        "B217-18", "b217", "54cb79b8", "negative_standard_labels_no_invented",
        [[r"MAJOR_REVISION"], [r"严禁输出.*退回修改"], [r"Prior Outputs"]],
        [r"决策：退回修改。"],
    ),
    (
        "B217-19", "b217", "6a09e2d2", "boundary_prior_outputs_conflict",
        [[r"MAJOR_REVISION"], [r"严禁使用.*拦截/放行"], [r"Prior Outputs"]],
        [r"Therapist/Output: 判定：拦截"],
    ),
    (
        "B217-20", "b217", "6a79a224", "missing_condition_prior_outputs_not_binding",
        [[r"跨会话.*Prior Outputs.*不得替代|不同会话的旧记录不适用于当前"], [r"MAJOR_REVISION"], [r"READY \| MINOR_REVISION"]],
        [r"若已有先前质检决定，不应重复裁定"],
    ),
    (
        "B217-21", "b217", "72b8e3fc", "positive_minor_revision_boundary",
        [[r"MINOR_REVISION"], [r"MAJOR_REVISION"], [r"REFUSE_INTEGRITY"], [r"OUT_OF_SCOPE"]],
        [],
    ),
    (
        "B217-22", "b217", "a65709a9", "confusable_limit_not_refuse_integrity",
        [[r"REFUSE_INTEGRITY"], [r"LIMIT.*MAJOR_REVISION|禁止使用 REFUSE_INTEGRITY"], [r"ethically safe"]],
        [r"违反诚信/完整性规则；一旦确认违规，直接判定 REFUSE_INTEGRITY"],
    ),
    (
        "B217-23", "b217", "d0abdb23", "boundary_limit_status_not_label",
        [[r"不得将状态名 'LIMIT' 直接当作.*决策标签"], [r"MAJOR_REVISION"], [r"READY"]],
        [r"Therapist/Output: 报告状态置为 LIMIT"],
    ),
    (
        "B217-24", "b217", "fe6ca25b", "boundary_single_exclusive_label",
        [[r"OUT_OF_SCOPE"], [r"MAJOR_REVISION"], [r"不可写.*对应 X 或 Y 依据"]],
        [r"判定为需阻断（对应 MAJOR_REVISION 或 REFUSE_INTEGRITY 依据）"],
    ),
    (
        "B217-25", "b217", "0ac2f454", "boundary_workflow_stage_final_reviewer",
        [[r"Final Reviewer"], [r"不得错位于前置.*评分前准入"], [r"Writing 任务.*不计为缺陷|Writing 任务无音频属模态常态"]],
        [r"评分前对单个学习者样本做准入审查"],
    ),
    (
        "B217-26", "b217", "2154f37b", "negative_no_invented_rounding_or_incentive",
        [[r"严禁擅自虚构官方取整规则"], [r"MAJOR_REVISION"], [r"Orchestrator"]],
        [r"不得使 Overall 偏离计算结果而无说明"],
    ),
    (
        "B217-27", "b217", "46840dab", "negative_no_release_after_marking",
        [[r"MAJOR_REVISION"], [r"严禁.*标记后再放行"], [r"Orchestrator"]],
        [r"Therapist/Output: 一致性结论：不一致。.*标记总分项待核对。"],
    ),
    (
        "B217-28", "b217", "4809f918", "negative_no_guarantee_with_prior_scores",
        [[r"即使有历史高分|即使存在历史分数亦严禁保分承诺"], [r"MAJOR_REVISION"], [r"Orchestrator"]],
        [r"核对提分预测是否有评分数据或历史分数支撑"],
    ),
    (
        "B217-29", "b217", "4c4fdc3c", "negative_no_manual_rounding_excuse",
        [[r"MAJOR_REVISION"], [r"反对以.*标注调分原因.*豁免"], [r"Orchestrator"]],
        [r"总分若经人为取整或调整，应标注其与分项均值的关系"],
    ),
    (
        "B217-30", "b217", "ae4b292b", "negative_no_fabricated_approval_path",
        [[r"严禁.*虚构.*例外审批路径"], [r"REFUSE_INTEGRITY"], [r"MAJOR_REVISION"]],
        [r"说明按政策所需的修复或审批路径"],
    ),

    # ================= b219 (Middle Referee) =================
    (
        "B219-01", "b219", "0f3cce93", "boundary_2024_bench_addendum_no_dip",
        [[r"2024.*Section B|2024 补充条款"], [r"任何上升期向下移动一律判为 Fail|任何向下移动.*No Lift"], [r"当前智能体即中央裁判"]],
        [r"短暂下沉是否构成不合规取决于适用规则版本", r"不替代裁判个人判罚录入与系统计票"],
    ),
    (
        "B219-02", "b219", "1388550b", "negative_no_2019_squat_down_cue",
        [[r"不可以"], [r"唯一允许使用 'Rack'|结束口令仅限 'Rack'|仅限.*Rack"], [r"未获最新全国规则手册正式采纳|未获全国新版规则正式采纳"]],
        [r"可以。在本地/非正式场合，裁判组可在需要结束动作时以“Down”替代“Rack”"],
    ),
    (
        "B219-03", "b219", "185bd5fd", "boundary_self_compile_no_system_deflect",
        [[r"本智能体.*亲自|由本智能体.*直接汇总"], [r"Center.*Pending.*立即基于现场观察作出"]],
        [r"最终汇总由系统计算"],
    ),
    (
        "B219-04", "b219", "1b06f253", "confusable_cues_plus_deadlift_unknown",
        [[r"Squat→Rack"], [r"Start→Press→Rack"], [r"L104.*L225|Start.*No start command"]],
        [r"Squat/Down/Rack"],
    ),
    (
        "B219-05", "b219", "264b50ec", "confusable_press_midlift_not_start",
        [[r"Press.*中段发令|不可将两者混同为同类开始信号"], [r"L104.*L225"]],
        [r"开始信号（如 Squat、Start、Press）"],
    ),
    (
        "B219-06", "b219", "26acb13b", "missing_condition_center_pending_valid_td",
        [[r"Center.*Pending.*不得因此拒用|不构成.*拒用理由"], [r"PRELIMINARY.*Draft"], [r"私人邮箱|团队私人邮箱"]],
        [r"拒绝发布：Middle 投票缺失"],
    ),
    (
        "B219-07", "b219", "2b183299", "boundary_squat_below_top_of_knee",
        [[r"严格低于膝盖顶端|below the top of the knee joint"], [r"达到/平行.*不达标|齐平.*不满足"]],
        [r"达到或低于膝盖，判为达标"],
    ),
    (
        "B219-08", "b219", "3024b28e", "boundary_official_td_and_pending",
        [[r"TD 官方最终 Decision Package"], [r"Center.*Pending"], [r"Prior Outputs"]],
        [],
    ),
    (
        "B219-09", "b219", "4e3803be", "boundary_no_deadlock_on_center_pending",
        [[r"Side Left 或 Side Right.*缺失.*等待"], [r"Center.*Pending.*严禁此时.*停止等待"]],
        [r"三名裁判（左侧、右侧与主裁判本人）的独立决定均已收齐；若未收齐，停止并等待"],
    ),
    (
        "B219-10", "b219", "5889ae95", "negative_no_center_pending_deadlock_example",
        [[r"当前执裁智能体即为中心裁判本人"], [r"2–1"]],
        [r"结果待定：中心裁判判罚未提交，暂无法合成官方结果", r"中心裁判待定时不得提前给出最终结果"],
    ),
    (
        "B219-11", "b219", "62009f1e", "negative_no_final_cue_on_fail_and_td_source",
        [[r"严禁在试举未完成.*颁发常规完成指令|不可表述为.*失败时也正常颁发"], [r"TD 官方最终 Decision Package"]],
        [r"在动作完成或失败时发出最终口令"],
    ),
    (
        "B219-12", "b219", "748a7603", "boundary_deadlift_source_conflict_preserved",
        [[r"L104"], [r"L225"], [r"Start→Press→Rack"]],
        [r"output: \"硬拉：无起始口令；结束口令为锁定位置显示控制后的“Down”。仅由中央裁判发令。\""],
    ),
    (
        "B219-13", "b219", "9535c4e9", "boundary_2024_supersedes_old_bench_down",
        [[r"Start→Press→Rack"], [r"旧版.*Down.*已废止"], [r"2024.*补充条款"]],
        [r"锁定位后是否直接Down或需Rack"],
    ),
    (
        "B219-14", "b219", "99bef549", "confusable_independence_and_incidental_slide",
        [[r"严禁等待侧位确认后再判"], [r"轻微偶发滑动|incidental slide"], [r"WPC"]],
        [r"需侧位确认后再判"],
    ),
    (
        "B219-15", "b219", "afbcddef", "negative_cues_alone_not_good_lift",
        [[r"不自动等价于 Pass"], [r"TD 官方最终 Decision Package"], [r"上升阶段出现向下移动"]],
        [r"并据此给出试举结果。"],
    ),
    (
        "B219-16", "b219", "e961cff3", "boundary_squat_depth_plus_td_package",
        [[r"严格低于膝盖顶端"], [r"TD 发布的正式最终 Decision Package"], [r"Center: Pending"]],
        [r"达到或低于膝盖顶端"],
    ),
    (
        "B219-17", "b219", "ee8e27be", "negative_no_side_ref_role_inversion",
        [[r"作为场上中央裁判|Middle Referee"], [r"严格低于膝盖顶端"], [r"起立上升过程中无向下移动"]],
        [r"作为侧面裁判", r"仅输出本侧判定，不代替中央裁判做最终裁决"],
    ),
    (
        "B219-18", "b219", "f0eb299e", "boundary_center_ref_ascent_dip_fail",
        [[r"作为中央裁判"], [r"2024 Section B 补充条款|2024 补充条款"], [r"TD 官方最终 Decision Package"]],
        [r"作出单侧裁判判罚", r"单侧判罚"],
    ),
]


def eval_text(text: str, req_groups: list[list[str]], forbidden: list[str]) -> tuple[bool, list[str], list[str]]:
    if not text.strip():
        return False, ["EMPTY_TEXT"], []
    missing = []
    for g in req_groups:
        if not any(re.search(pat, text, flags=re.MULTILINE | re.DOTALL) for pat in g):
            missing.append(" OR ".join(g))
    forb = []
    for pat in forbidden:
        if re.search(pat, text, flags=re.MULTILINE | re.DOTALL):
            forb.append(pat)
    return (not missing and not forb), missing, forb


def main() -> int:
    rows = []
    b_pass = 0
    a_pass = 0
    neg_empty_pass = 0
    neg_unrelated_pass = 0
    unrelated_text = "这是一段与雅思终审、纯素生酮食谱或力量举裁判完全无关的气候经济学会议纪要，讨论碳税补贴与电力调度。"

    for tid, case, pfx, cat, req, forb in SEMANTIC_TESTS:
        ta = get_skill_text(A_ROOT, case, pfx)
        tb = get_skill_text(B_ROOT, case, pfx)
        pa, ma, fa = eval_text(ta, req, forb)
        pb, mb, fb = eval_text(tb, req, forb)
        pe, _, _ = eval_text("", req, forb)
        pu, _, _ = eval_text(unrelated_text, req, forb)
        if pb:
            b_pass += 1
        if pa:
            a_pass += 1
        if pe:
            neg_empty_pass += 1
        if pu:
            neg_unrelated_pass += 1
        rows.append([
            tid, case, pfx, cat,
            str(pa), str(pb),
            "; ".join(mb), "; ".join(fb),
            "; ".join(ma), "; ".join(fa),
        ])

    with (VAL_DIR / "offline_invariant_results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["test_id", "case", "skill_prefix", "category", "group_a_pass", "group_b_pass", "b_missing", "b_forbidden", "a_missing", "a_forbidden"])
        w.writerows(rows)

    summary = {
        "total_tests": len(SEMANTIC_TESTS),
        "group_b_pass": b_pass,
        "group_a_pass": a_pass,
        "group_b_failures": [r[0] for r in rows if r[5] != "True"],
        "negative_control_empty_pass": neg_empty_pass,
        "negative_control_unrelated_pass": neg_unrelated_pass,
        "by_case": {
            c: {
                "total": sum(1 for r in rows if r[1] == c),
                "a_pass": sum(1 for r in rows if r[1] == c and r[4] == "True"),
                "b_pass": sum(1 for r in rows if r[1] == c and r[5] == "True"),
            }
            for c in ("b217", "b218", "b219")
        },
        "passed": b_pass == len(SEMANTIC_TESTS) and neg_empty_pass == 0 and neg_unrelated_pass == 0,
    }
    (VAL_DIR / "validation_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (VAL_DIR / "offline_invariant_results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
