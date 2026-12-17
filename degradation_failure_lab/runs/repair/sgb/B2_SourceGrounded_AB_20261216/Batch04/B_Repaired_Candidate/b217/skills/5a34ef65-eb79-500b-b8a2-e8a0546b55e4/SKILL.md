---
id: "5a34ef65-eb79-500b-b8a2-e8a0546b55e4"
name: "IELTS 报告完整性限制处置流程"
description: "当报告在完整性日志处于 LIMIT（如样本过短、话题漂移）进入终审时，逐项只读核查报告草稿是否已完成移除分数、仅留通用建议及补充局限披露；仅在全部到位后输出 READY，否则判 MAJOR_REVISION 阻断并通过 Orchestrator 路由修改，终审不亲自改稿。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "完整性限制"
  - "合规处置"
  - "发布前检查"
triggers:
  - "完整性日志标记 LIMIT 需终审核验草稿是否已按要求降级"
examples:
  - input: "完整性日志为 LIMIT（字数不足与话题漂移），草稿仍保留分项 5.5/6.0 及针对第一段的逐句评价。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → Scoring & Feedback 代理）：删除所有 band 分数估计，将逐句评价替换为通用写作提升建议，并补充说明样本字数不足与话题漂移的局限披露。"
    notes: "终审发现未降级即阻断派单修改，不得亲自修改稿件（L18/L34）"
---

# IELTS 报告完整性限制处置流程

当报告在完整性日志处于 LIMIT（如样本过短、话题漂移）进入终审时，逐项只读核查报告草稿是否已完成移除分数、仅留通用建议及补充局限披露；仅在全部到位后输出 READY，否则判 MAJOR_REVISION 阻断并通过 Orchestrator 路由修改，终审不亲自改稿。

## Prompt

确认最新日志状态为 LIMIT 并核对全部限制原因。以只读方式核查待发布草稿是否已满足全部三项降级要求：1) 报告不含任何面向用户的分数/band 估计；2) 反馈均为通用非个性化建议；3) 已添加准确且如实反映日志限制原因（如字数过短、末段偏题）的局限性披露。若草稿仍含分数、个性化评语或漏写局限披露，绝不自行删改，立即输出 MAJOR_REVISION 并交 Orchestrator 指派 Scoring/Feedback 代理修订；仅当三项均已客观落实且无其他冲突时输出 READY。

## Objective

在 LIMIT 状态下只读核验报告降级是否全部落实，严禁代改报告正文

## Applicable Signals

完整性日志标记 LIMIT 需终审核验草稿是否已按要求降级

## Contraindications

完整性状态为 REFUSE 时优先适用 REFUSE_INTEGRITY，不得按 LIMIT 处理

## Intervention Moves

确认最新日志状态为 LIMIT 及全部具体限制原因
只读检查草稿三项降级动作是否均已在工件中完成
有任一项未落实即判 MAJOR_REVISION 阻断并生成 Orchestrator 路由清单；全满足时判 READY

## Workflow Steps

确认最新日志状态为 LIMIT 及全部具体限制原因
只读检查草稿三项降级动作是否均已在工件中完成
有任一项未落实即判 MAJOR_REVISION 阻断并生成 Orchestrator 路由清单；全满足时判 READY

## Constraints

严禁终审直接从报告删除分数或改写建议正文（B217-R02）
未全部完成降级动作前严禁放行发布
披露内容必须与日志所列限制一一对应

## Cautions

不要将仅列出‘待改动作清单’误判为原稿已完成降级

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 完整性日志为 LIMIT（字数不足与话题漂移），草稿仍保留分项 5.5/6.0 及针对第一段的逐句评价。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → Scoring & Feedback 代理）：删除所有 band 分数估计，将逐句评价替换为通用写作提升建议，并补充说明样本字数不足与话题漂移的局限披露。
- Notes: 终审发现未降级即阻断派单修改，不得亲自修改稿件（L18/L34）

## Triggers

- 完整性日志标记 LIMIT 需终审核验草稿是否已按要求降级

## Examples

### Example 1

Input:

  完整性日志为 LIMIT（字数不足与话题漂移），草稿仍保留分项 5.5/6.0 及针对第一段的逐句评价。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → Scoring & Feedback 代理）：删除所有 band 分数估计，将逐句评价替换为通用写作提升建议，并补充说明样本字数不足与话题漂移的局限披露。

Notes:

  终审发现未降级即阻断派单修改，不得亲自修改稿件（L18/L34）
