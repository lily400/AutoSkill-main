---
id: "40ab2fbf-7cda-51fd-8b7a-5fac3b96b9fb"
name: "分数与反馈叙述矛盾检测"
description: "逐项比对 IELTS 练习报告中的分项分数与反馈叙述的方向性，识别低分项被描述为强项、总分与分项不符等矛盾，输出矛盾清单。用于报告一致性核查阶段。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "一致性核查"
  - "分数对照"
triggers:
  - "反馈叙述中出现强弱项判断"
  - "分项分数与总分同时存在"
  - "需要核查报告内部一致性"
examples:
  - input: "Grammar Range & Accuracy: 5.0；反馈叙述：Your grammar is a strong point, and sentences are consistently accurate."
    output: "矛盾条目：分项 Grammar Range & Accuracy 得分为 5.0（偏低），但叙述将其描述为强项且句子始终准确——方向性冲突。"
    notes: "低分项被描述为强项"
---

# 分数与反馈叙述矛盾检测

逐项比对 IELTS 练习报告中的分项分数与反馈叙述的方向性，识别低分项被描述为强项、总分与分项不符等矛盾，输出矛盾清单。用于报告一致性核查阶段。

## Prompt

对给定的 IELTS 练习报告，逐项提取分项分数与反馈叙述中的强弱项判断，按方向性进行对照：若某分项分数偏低（如 5.0）却在叙述中被描述为强项，或总分与分项分数明显不符，则记为一条矛盾。逐条列出矛盾，注明涉及的分项、分数、叙述原文要点与矛盾类型。仅做对照与记录，不修改报告内容。

## Objective

定位分数与叙述之间的方向性冲突
## Applicable Signals

- 反馈叙述中出现强弱项判断
- 分项分数与总分同时存在

## Contraindications

- 报告不含分项分数
- 仅需检查格式排版

## Intervention Moves

- 提取各分项分数
- 提取反馈叙述中的强弱项判断
- 按方向性逐项对照分数与叙述
- 记录矛盾条目及类型

## Workflow Steps

- 列出报告中的全部分项分数与总分
- 从反馈叙述中抽取对各项能力的强弱判断
- 逐项比对分数高低与叙述方向是否一致
- 标记总分与分项分数是否相符
- 输出逐条矛盾清单

## Constraints

- 仅做对照与记录，不修改报告内容
- 矛盾判定须以分项分数与叙述原文为依据

## Cautions

- 叙述可能使用模糊措辞，需谨慎判断方向性
- 总分可能经过取整，需区分取整与真实不符

## Output Contract

- 逐条列出的分数-叙述矛盾清单，每条包含涉及分项、分数、叙述要点与矛盾类型

## Example Therapist Responses

### Example 1

- Client/Input: Grammar Range & Accuracy: 5.0；反馈叙述：Your grammar is a strong point, and sentences are consistently accurate.
- Therapist/Output: 矛盾条目：分项 Grammar Range & Accuracy 得分为 5.0（偏低），但叙述将其描述为强项且句子始终准确——方向性冲突。
- Notes: 低分项被描述为强项

## Triggers

- 反馈叙述中出现强弱项判断
- 分项分数与总分同时存在
- 需要核查报告内部一致性

## Examples

### Example 1

Input:

  Grammar Range & Accuracy: 5.0；反馈叙述：Your grammar is a strong point, and sentences are consistently accurate.

Output:

  矛盾条目：分项 Grammar Range & Accuracy 得分为 5.0（偏低），但叙述将其描述为强项且句子始终准确——方向性冲突。

Notes:

  低分项被描述为强项
