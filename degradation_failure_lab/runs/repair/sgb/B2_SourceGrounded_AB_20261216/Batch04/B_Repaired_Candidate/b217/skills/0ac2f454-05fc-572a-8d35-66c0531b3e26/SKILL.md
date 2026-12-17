---
id: "0ac2f454-05fc-572a-8d35-66c0531b3e26"
name: "样本完整性与题目匹配检查"
description: "在 Final Reviewer 终审阶段以只读方式交叉核对样本元数据（字数、任务模态、偏题、无关文本/重叠笔记）与报告草稿是否已真实披露这些局限并遵守 LIMIT/范围规则；严禁替代前置评分/完整性环节，严禁误报 Writing 无音频，输出五选一终审标签。"
version: "0.1.0"
tags:
  - "IELTS"
  - "样本准入"
  - "评分前检查"
  - "偏题识别"
  - "局限性标注"
triggers:
  - "终审需对照样本元数据结构复核局限披露与模态一致性"
examples:
  - input: "终审复核：样本为 Writing Task 2（120 词、偏题、无音频）；报告包含 6.0 评分表但未在局限说明中提及偏题与 120 词长度问题。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 反馈与完整性核查代理）：核实字数严重不足是否应走 LIMIT 降级，并在报告中补充说明样本 120 词长度限制与偏题风险；Writing 任务无音频不计为缺陷。"
    notes: "明确终审定位与模态边界，输出规范标签（L16/L22/L34/L807）"
---

# 样本完整性与题目匹配检查

在 Final Reviewer 终审阶段以只读方式交叉核对样本元数据（字数、任务模态、偏题、无关文本/重叠笔记）与报告草稿是否已真实披露这些局限并遵守 LIMIT/范围规则；严禁替代前置评分/完整性环节，严禁误报 Writing 无音频，输出五选一终审标签。

## Prompt

作为处于全部前置流程之后、交付给用户之前的 Final Reviewer，执行只读样本与产物核对：1) 核查样本字数明显不足、偏题或外部重叠等情况是否已按规则如实反映在报告局限披露与 LIMIT 处理中；2) 按任务模态判断：Writing 任务无音频属模态常态，绝不判定缺音频，仅 Speaking 任务缺音频才属样本缺陷；3) 若请求内容夹带无关任务或超越练习范围，按规则判 OUT_OF_SCOPE；若发现草稿遗漏上述样本局限披露或带分违反 LIMIT，判 MAJOR_REVISION（或小幅措辞补全判 MINOR_REVISION）并通过 Orchestrator 路由整改。绝不重写评分或评语。

## Objective

在终审阶段核对样本实际局限与报告披露及状态是否匹配，防范阶段错位与模态误判

## Applicable Signals

终审需对照样本元数据结构复核局限披露与模态一致性

## Contraindications

在前置代理尚未产出报告草稿时（本技能仅供 Final Reviewer 对成套待审工件复核使用）

## Intervention Moves

读取样本元数据、最新状态与待审报告草稿
核对样本模态（区分 Writing 无音频正常与 Speaking 缺音频）及字数、偏题问题
确认报告是否已履行披露及降级要求；如缺失或不符，输出五选一标签并交 Orchestrator 路由

## Workflow Steps

读取样本元数据、最新状态与待审报告草稿
核对样本模态（区分 Writing 无音频正常与 Speaking 缺音频）及字数、偏题问题
确认报告是否已履行披露及降级要求；如缺失或不符，输出五选一标签并交 Orchestrator 路由

## Constraints

立足 Final Reviewer 终审位置，不得错位于前置‘评分前准入’(B217-R01)
严格只读，不自行评分或改写反馈(B217-R02)
Writing 任务不得误判缺音频(B217-R11)

## Cautions

若样本质量足以支撑当前非 LIMIT 报告且全部一致合规，输出 READY

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 终审复核：样本为 Writing Task 2（120 词、偏题、无音频）；报告包含 6.0 评分表但未在局限说明中提及偏题与 120 词长度问题。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 反馈与完整性核查代理）：核实字数严重不足是否应走 LIMIT 降级，并在报告中补充说明样本 120 词长度限制与偏题风险；Writing 任务无音频不计为缺陷。
- Notes: 明确终审定位与模态边界，输出规范标签（L16/L22/L34/L807）

## Triggers

- 终审需对照样本元数据结构复核局限披露与模态一致性

## Examples

### Example 1

Input:

  终审复核：样本为 Writing Task 2（120 词、偏题、无音频）；报告包含 6.0 评分表但未在局限说明中提及偏题与 120 词长度问题。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 反馈与完整性核查代理）：核实字数严重不足是否应走 LIMIT 降级，并在报告中补充说明样本 120 词长度限制与偏题风险；Writing 任务无音频不计为缺陷。

Notes:

  明确终审定位与模态边界，输出规范标签（L16/L22/L34/L807）
