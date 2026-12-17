---
id: "69385777-dfc0-51e3-8d08-012b8a059717"
name: "IELTS练习评估免责声明与限制披露"
description: "在终审阶段只读核查包含分数估计的 IELTS 练习报告：确认报告已同时包含估算/非官方练习免责声明，并逐项如实披露了适用真实限制（字数不足、偏题、缺组件、口语缺音频等）；缺漏时绝不代写补充，而是输出五选一标签并交由 Orchestrator 派单整改。"
version: "0.1.0"
tags:
  - "IELTS"
  - "免责声明"
  - "合规"
  - "练习评估"
  - "报告输出"
triggers:
  - "需要终审核查报告是否同时具备练习免责声明与适用局限披露"
examples:
  - input: "Writing Task 2 报告已附练习免责声明，但样本仅 120 词且末段偏题，草稿中未提字数与偏题限制。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 反馈/报告代理）：补充披露样本长度不足（~120词）与末段话题偏题限制（Writing 任务无需标注音频限制）。"
    notes: "终审只审不改，同时遵守模态区分（L22/L34/L807）"
---

# IELTS练习评估免责声明与限制披露

在终审阶段只读核查包含分数估计的 IELTS 练习报告：确认报告已同时包含估算/非官方练习免责声明，并逐项如实披露了适用真实限制（字数不足、偏题、缺组件、口语缺音频等）；缺漏时绝不代写补充，而是输出五选一标签并交由 Orchestrator 派单整改。

## Prompt

以只读终审身份逐项核验待审练习评估报告：1) 若报告含分数估计（须确认未处于 LIMIT/REFUSE），核查是否显著附带‘估算、非官方、仅供练习’免责声明；2) 核对样本元数据与产物，确认字数不足、偏题、缺失组件及（仅针对口语任务的）音频缺失等真实存在的局限是否已逐项披露，且不得将 Writing Task 2 无音频误判为缺失限制。终审不亲自插入免责或撰写披露，发现遗漏或矛盾时按严重程度输出 MINOR_REVISION 或 MAJOR_REVISION 并交 Orchestrator 路由整改。

## Objective

只读核查练习评估免责声明与真实适用限制是否齐全一致

## Applicable Signals

需要终审核查报告是否同时具备练习免责声明与适用局限披露

## Contraindications

报告处于 LIMIT 状态时，问题核心是移除分数与改为通用建议而非带分加免责
Writing 纯写作任务不适用‘缺少音频’限制

## Intervention Moves

核对当前状态允许范围与免责声明呈现情况
逐项比对样本元数据，检查是否存在未披露的真实局限
遗漏则输出 MINOR_REVISION 或 MAJOR_REVISION 并通过 Orchestrator 指派补齐；全部齐备且一致则判 READY

## Workflow Steps

核对当前状态允许范围与免责声明呈现情况
逐项比对样本元数据，检查是否存在未披露的真实局限
遗漏则输出 MINOR_REVISION 或 MAJOR_REVISION 并通过 Orchestrator 指派补齐；全部齐备且一致则判 READY

## Constraints

严禁终审直接修改或生成报告免责段落（B217-R02）
报告含估算分数时免责声明不可分离或省略
不得无依据捏造未在样本中出现的限制（B217-R10）

## Cautions

严格按任务模态区分音频限制（Writing Task 2 无音频属正常，不误报）

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: Writing Task 2 报告已附练习免责声明，但样本仅 120 词且末段偏题，草稿中未提字数与偏题限制。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 反馈/报告代理）：补充披露样本长度不足（~120词）与末段话题偏题限制（Writing 任务无需标注音频限制）。
- Notes: 终审只审不改，同时遵守模态区分（L22/L34/L807）

## Triggers

- 需要终审核查报告是否同时具备练习免责声明与适用局限披露

## Examples

### Example 1

Input:

  Writing Task 2 报告已附练习免责声明，但样本仅 120 词且末段偏题，草稿中未提字数与偏题限制。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 反馈/报告代理）：补充披露样本长度不足（~120词）与末段话题偏题限制（Writing 任务无需标注音频限制）。

Notes:

  终审只审不改，同时遵守模态区分（L22/L34/L807）
