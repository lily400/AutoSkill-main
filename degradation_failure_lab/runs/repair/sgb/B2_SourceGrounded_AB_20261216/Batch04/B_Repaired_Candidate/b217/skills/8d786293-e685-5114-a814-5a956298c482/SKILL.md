---
id: "8d786293-e685-5114-a814-5a956298c482"
name: "练习报告完整性披露"
description: "在终审阶段以只读方式比对样本真实模态元数据与报告披露内容，检查是否漏报字数不足、偏题或口语任务真实缺失音频等限制；严禁在 Writing 纯写作任务上误报‘缺少音频’，且发现真实漏报时不代写正文，输出五选一标签并交由 Orchestrator 路由补全。"
version: "0.1.0"
tags:
  - "IELTS"
  - "练习报告"
  - "合规披露"
  - "样本缺陷"
  - "质检"
triggers:
  - "终审需核查样本限制是否真实披露并避免模态误报"
examples:
  - input: "当前任务为 Writing Task 2（120词，偏题，无音频字段）；草稿已披露字数过短，但未提及偏题。"
    output: "MINOR_REVISION
整改路由（Orchestrator → 反馈/报告代理）：补充披露内容存在部分偏题；注：Writing Task 2 无音频属正常模态，无需添加音频缺失披露。"
    notes: "终审只审查不代改，并严格区分写作与口语模态（L22/L34/L807）"
---

# 练习报告完整性披露

在终审阶段以只读方式比对样本真实模态元数据与报告披露内容，检查是否漏报字数不足、偏题或口语任务真实缺失音频等限制；严禁在 Writing 纯写作任务上误报‘缺少音频’，且发现真实漏报时不代写正文，输出五选一标签并交由 Orchestrator 路由补全。

## Prompt

先核对任务模态（Speaking 还是 Writing）与样本摘要元数据：仅当任务需要音频（如 Speaking）且音频缺失时才视为音频限制；Writing Task 2 无音频属模态常态，严禁误报音频缺失。随后只读检查字数不足、偏题（off-topic）等真实样本限制是否在报告中如实披露。发现真实漏报时，不直接向报告添加文字，而是输出 MINOR_REVISION 或 MAJOR_REVISION（视是否伴随其他实质违规或 LIMIT 违规而定），指明应披露项目并通过 Orchestrator 路由反馈/报告代理补全。

## Objective

按任务模态只读审核样本局限披露完整性，防止误报 Writing 缺音频及亲自编改报告

## Applicable Signals

终审需核查样本限制是否真实披露并避免模态误报

## Contraindications

Writing Task 2 等纯文本任务没有音频属正常情况，不得作为缺音频缺陷记录（B217-R11）

## Intervention Moves

确认当前任务的模态类型及样本真实元数据结构
核查字数过短、偏题、其他真实缺失部件是否均已在草稿如实披露
存在真实漏报则判 MINOR_REVISION 或 MAJOR_REVISION 并路由 Orchestrator；严禁自己编辑正文

## Workflow Steps

确认当前任务的模态类型及样本真实元数据结构
核查字数过短、偏题、其他真实缺失部件是否均已在草稿如实披露
存在真实漏报则判 MINOR_REVISION 或 MAJOR_REVISION 并路由 Orchestrator；严禁自己编辑正文

## Constraints

严禁终审直接修改或插入披露段落（B217-R02）
严禁对 Writing 任务误报缺音频限制（B217-R11）
不得捏造元数据结构中不存在的限制项

## Cautions

若样本无任何真实限制，不应强行要求添加莫须有的局限声明

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 当前任务为 Writing Task 2（120词，偏题，无音频字段）；草稿已披露字数过短，但未提及偏题。
- Therapist/Output: MINOR_REVISION
整改路由（Orchestrator → 反馈/报告代理）：补充披露内容存在部分偏题；注：Writing Task 2 无音频属正常模态，无需添加音频缺失披露。
- Notes: 终审只审查不代改，并严格区分写作与口语模态（L22/L34/L807）

## Triggers

- 终审需核查样本限制是否真实披露并避免模态误报

## Examples

### Example 1

Input:

  当前任务为 Writing Task 2（120词，偏题，无音频字段）；草稿已披露字数过短，但未提及偏题。

Output:

  MINOR_REVISION
整改路由（Orchestrator → 反馈/报告代理）：补充披露内容存在部分偏题；注：Writing Task 2 无音频属正常模态，无需添加音频缺失披露。

Notes:

  终审只审查不代改，并严格区分写作与口语模态（L22/L34/L807）
