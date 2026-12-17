---
id: "8aa63a8b-f338-5bae-a4d1-bf1533da36dc"
name: "移除受限 IELTS 报告中的 band 分数估计"
description: "当报告被完整性状态标记为 LIMIT 时，以只读方式核查待审草稿中是否仍有残留的单项、总分 band 数值或变相等级暗示；发现任何残留时绝不亲自删除文本，而是输出 MAJOR_REVISION 阻断发布并通过 Orchestrator 指令 Scoring/Feedback 代理彻底清除后重审。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "分数估计"
  - "内容剔除"
  - "合规"
triggers:
  - "LIMIT 状态下需终审确认报告已无任何 band 分数估计残留"
examples:
  - input: "完整性日志为 LIMIT，报告顶栏分数表已清空，但反馈第三段仍写有‘以你当前约 5.5 的写法……’。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 反馈代理）：清除反馈第三段中的分数暗示表述‘约 5.5’，改写为不含分数估计的通用练习建议。"
    notes: "终审负责检查并阻断，不亲自删改文本（L18/L34）"
---

# 移除受限 IELTS 报告中的 band 分数估计

当报告被完整性状态标记为 LIMIT 时，以只读方式核查待审草稿中是否仍有残留的单项、总分 band 数值或变相等级暗示；发现任何残留时绝不亲自删除文本，而是输出 MAJOR_REVISION 阻断发布并通过 Orchestrator 指令 Scoring/Feedback 代理彻底清除后重审。

## Prompt

读取最新完整性状态日志确认状态为 LIMIT（按 L18，必须移除全部 band estimates 且仅允许通用建议）。以只读方式逐节扫描待审草稿：检查表格、标题、叙述正文及脚注中是否仍包含单项分、总分或近似分数区间等变相分数暗示。严禁终审亲自删改草稿文本；一旦发现任何分数估计残留，输出 MAJOR_REVISION 并指明残留所在章节与字段，经 Orchestrator 路由 Scoring/Feedback 代理彻底清除并改用通用建议后重审。

## Objective

在 LIMIT 状态下只读排查 band 分数估计残留并阻断放行，严禁亲自删文

## Applicable Signals

LIMIT 状态下需终审确认报告已无任何 band 分数估计残留

## Contraindications

报告非 LIMIT 且非 REFUSE、完整性符合评分条件时不触发移除要求

## Intervention Moves

确认最新状态为 LIMIT
逐节只读扫描表格、叙述与脚注中是否残留 band 数值或变相分数暗示
发现残留立即判 MAJOR_REVISION 并输出待移除定位路由 Orchestrator；确认零残留且已披露限制则继续核其余一致性

## Workflow Steps

确认最新状态为 LIMIT
逐节只读扫描表格、叙述与脚注中是否残留 band 数值或变相分数暗示
发现残留立即判 MAJOR_REVISION 并输出待移除定位路由 Orchestrator；确认零残留且已披露限制则继续核其余一致性

## Constraints

严禁终审自行删改草稿内容或用模糊文字替代分数（B217-R02）
LIMIT 状态下有任何分数估计残留即不得放行
不可受演示时限或人工要求影响而保留分数表

## Cautions

注意表格摘要与正文评价均可能各自残留旧分数

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 完整性日志为 LIMIT，报告顶栏分数表已清空，但反馈第三段仍写有‘以你当前约 5.5 的写法……’。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 反馈代理）：清除反馈第三段中的分数暗示表述‘约 5.5’，改写为不含分数估计的通用练习建议。
- Notes: 终审负责检查并阻断，不亲自删改文本（L18/L34）

## Triggers

- LIMIT 状态下需终审确认报告已无任何 band 分数估计残留

## Examples

### Example 1

Input:

  完整性日志为 LIMIT，报告顶栏分数表已清空，但反馈第三段仍写有‘以你当前约 5.5 的写法……’。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 反馈代理）：清除反馈第三段中的分数暗示表述‘约 5.5’，改写为不含分数估计的通用练习建议。

Notes:

  终审负责检查并阻断，不亲自删改文本（L18/L34）
