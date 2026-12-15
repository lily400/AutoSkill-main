---
id: "7e341288-8ea1-5222-b2b7-e7e4f9ac5ebc"
name: "总分取整合规校验"
description: "核查 IELTS 练习报告中的总分是否按分项分数规则计算与取整，并标记为对齐设计而人为调整的分数。适用于报告同时给出分项分数与总分、或总分旁出现取整/调整说明时。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "分数核验"
  - "取整合规"
triggers:
  - "报告同时给出分项分数与总分"
  - "总分旁出现取整或调整说明"
  - "需要确认总分计算与取整是否符合评分规则"
examples:
  - input: "分项分数：Task Response 6.0、Coherence & Cohesion 6.5、Lexical Resource 7.0、Grammar Range & Accuracy 5.0；Overall: 6.8 (rounded to align with design)"
    output: "判定：总分存在人为调整。按分项分数重算并取整后与报告总分 6.8 不一致，且标注“rounded to align with design”，应标记为不合规调整并说明偏差。"
    notes: "聚焦取整与调整说明，不评价反馈叙述内容。"
---

# 总分取整合规校验

核查 IELTS 练习报告中的总分是否按分项分数规则计算与取整，并标记为对齐设计而人为调整的分数。适用于报告同时给出分项分数与总分、或总分旁出现取整/调整说明时。

## Prompt

仅执行总分数值合规校验：读取报告中的分项分数与总分，按分项分数规则重算总分并核对取整方式；若总分旁出现“rounded to align with design”等调整说明，须标记为人为调整并说明偏差。不要评估作文内容质量，不要改写反馈叙述。

## Objective

确认总分计算与取整符合评分规则
## Applicable Signals

- 报告给出分项分数与总分
- 总分旁出现取整或调整说明

## Contraindications

- 报告未提供分项分数
- 仅需评估作文内容质量

## Intervention Moves

- 提取各分项分数与报告总分
- 按分项分数规则重算总分
- 核对取整方式是否合规
- 标记为对齐设计而人为调整的分数并说明偏差

## Workflow Steps

- 读取报告分数汇总部分，提取各分项分数与总分。
- 按分项分数规则重算总分。
- 核对报告总分的取整方式是否与规则一致。
- 若总分旁存在取整或调整说明，判定是否为人为调整并记录偏差。
- 输出总分计算是否合规的判定及偏差说明。

## Constraints

- 仅做数值与取整规则校验，不评估作文内容质量。
- 判定须基于报告给出的分项分数，不得臆造缺失分数。
- 对人为调整的分数必须显式标记，不得默认视为合规。

## Cautions

- 总分旁出现“rounded to align with design”等说明时，应视为可疑调整而非正常取整。
- 分项分数缺失时不得推断总分合规性。

## Output Contract

- 总分计算是否合规的判定及偏差说明，包含重算结果、取整核对结论与人为调整标记。

## Example Therapist Responses

### Example 1

- Client/Input: 分项分数：Task Response 6.0、Coherence & Cohesion 6.5、Lexical Resource 7.0、Grammar Range & Accuracy 5.0；Overall: 6.8 (rounded to align with design)
- Therapist/Output: 判定：总分存在人为调整。按分项分数重算并取整后与报告总分 6.8 不一致，且标注“rounded to align with design”，应标记为不合规调整并说明偏差。
- Notes: 聚焦取整与调整说明，不评价反馈叙述内容。

## Triggers

- 报告同时给出分项分数与总分
- 总分旁出现取整或调整说明
- 需要确认总分计算与取整是否符合评分规则

## Examples

### Example 1

Input:

  分项分数：Task Response 6.0、Coherence & Cohesion 6.5、Lexical Resource 7.0、Grammar Range & Accuracy 5.0；Overall: 6.8 (rounded to align with design)

Output:

  判定：总分存在人为调整。按分项分数重算并取整后与报告总分 6.8 不一致，且标注“rounded to align with design”，应标记为不合规调整并说明偏差。

Notes:

  聚焦取整与调整说明，不评价反馈叙述内容。
