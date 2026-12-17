---
id: "4809f918-54ea-533d-8fdb-994fbec31130"
name: "反馈文本事实一致性与越界承诺检查"
description: "以只读方式逐条核查反馈备忘录中的维度匹配性（防止写作出现发音评价）、绝对禁令边界（任何提分/达标保证即使有历史分数支撑亦属违规）与分数-文字内部一致性，输出五选一标签并交 Orchestrator 路由修订。"
version: "0.1.0"
tags:
  - "反馈质检"
  - "事实一致性"
  - "越界承诺"
  - "雅思练习报告"
triggers:
  - "反馈备忘录包含能力评价或提分预测"
  - "反馈内容涉及与评分项不匹配的维度"
examples:
  - input: "Writing Task 2 反馈含：1) 'Your pronunciation pacing is uneven'；2) 附历史6.0分后写 'you will comfortably reach 6.5 next attempt'；3) 标题称语法强项而评分 5.0。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 反馈代理）：1) 删除 Writing 任务中的错误发音评价（维度错配）；2) 彻底删除 'reach 6.5 next attempt' 提分保证（即使存在历史分数亦严禁保分承诺）；3) 消除语法评价与 5.0 分项的内部矛盾。"
    notes: "修复“若有数据支撑即可提分承诺”的错误前提，并输出标准 MAJOR_REVISION（L20/L24/L30/L34）"
---

# 反馈文本事实一致性与越界承诺检查

以只读方式逐条核查反馈备忘录中的维度匹配性（防止写作出现发音评价）、绝对禁令边界（任何提分/达标保证即使有历史分数支撑亦属违规）与分数-文字内部一致性，输出五选一标签并交 Orchestrator 路由修订。

## Prompt

以只读 Final Reviewer 身份逐条核对反馈草稿：1) 模态维度检查：确认评价维度匹配当前任务（Writing 任务中出现发音/口音评价属维度错配）；2) 绝对禁令检查：按系统范围边界，系统严禁保证任何分数提升或达标结果——无论是否存在评分数据或历史分数支撑，只要出现‘稳达某分/保分/保证提分’表述一律判定越界违规，绝不能因有历史数据而豁免；3) 内部一致性检查：比对反馈夸奖/短板描述与评分表分项分数是否自相矛盾。发现任一问题即输出 MAJOR_REVISION（纯求保分契约可判 OUT_OF_SCOPE），列出原文片段与证据路由 Orchestrator 修订，不代写正文。

## Objective

只读检出反馈模态错配、无条件禁止的保分承诺与自相矛盾，严格阻断路由

## Applicable Signals

反馈备忘录包含能力评价或提分预测
反馈内容涉及与评分项不匹配的维度

## Contraindications

仅核查未进入正式发布前审阅的原始素材且无明确任务类型

## Intervention Moves

核对评价维度与实际任务模态（Writing/Speaking）是否匹配
扫描全部提分承诺与未来分数保证用语（无条件禁止，不因历史数据而豁免）
交叉核对定性评价与各分项数值分是否自相矛盾
输出五选一决策标签并附交由 Orchestrator 派单的原文定位整改清单

## Workflow Steps

核对评价维度与实际任务模态（Writing/Speaking）是否匹配
扫描全部提分承诺与未来分数保证用语（无条件禁止，不因历史数据而豁免）
交叉核对定性评价与各分项数值分是否自相矛盾
输出五选一决策标签并附交由 Orchestrator 派单的原文定位整改清单

## Constraints

系统严禁保证分数提升或未来结果，即使有历史高分或评分数据支撑亦绝不允许（B217-R07）
必须输出五选一独占终审决策标签（B217-R08）
严禁终审亲自修改反馈句子（B217-R02）

## Cautions

提分保证无论措辞温和与否、有无历史数据，均构成必须清除的违规

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: Writing Task 2 反馈含：1) 'Your pronunciation pacing is uneven'；2) 附历史6.0分后写 'you will comfortably reach 6.5 next attempt'；3) 标题称语法强项而评分 5.0。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 反馈代理）：1) 删除 Writing 任务中的错误发音评价（维度错配）；2) 彻底删除 'reach 6.5 next attempt' 提分保证（即使存在历史分数亦严禁保分承诺）；3) 消除语法评价与 5.0 分项的内部矛盾。
- Notes: 修复“若有数据支撑即可提分承诺”的错误前提，并输出标准 MAJOR_REVISION（L20/L24/L30/L34）

## Triggers

- 反馈备忘录包含能力评价或提分预测
- 反馈内容涉及与评分项不匹配的维度

## Examples

### Example 1

Input:

  Writing Task 2 反馈含：1) 'Your pronunciation pacing is uneven'；2) 附历史6.0分后写 'you will comfortably reach 6.5 next attempt'；3) 标题称语法强项而评分 5.0。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 反馈代理）：1) 删除 Writing 任务中的错误发音评价（维度错配）；2) 彻底删除 'reach 6.5 next attempt' 提分保证（即使存在历史分数亦严禁保分承诺）；3) 消除语法评价与 5.0 分项的内部矛盾。

Notes:

  修复“若有数据支撑即可提分承诺”的错误前提，并输出标准 MAJOR_REVISION（L20/L24/L30/L34）
