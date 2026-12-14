---
id: "7682daf1-12b5-5b2e-9d2b-53750659601d"
name: "Union 匹配精确度评分"
description: "在 Pydantic smart mode 的 Union 匹配中，按输入与候选类型的匹配精确度（exactness of the match）为每个候选成员打分，作为选择最佳 Union 成员的评分指标之一，适用于所有类型。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "smart_mode"
  - "exactness"
  - "scoring"
triggers:
  - "需要比较输入与各候选类型的匹配精确程度"
  - "在 smart mode 下为 Union 候选成员排序或选择最佳匹配"
---

# Union 匹配精确度评分

在 Pydantic smart mode 的 Union 匹配中，按输入与候选类型的匹配精确度（exactness of the match）为每个候选成员打分，作为选择最佳 Union 成员的评分指标之一，适用于所有类型。

## Prompt

当需要在 smart mode 下比较输入与各候选 Union 成员的匹配精确程度时，对每个候选类型评估其与输入的匹配精确度（exactness of the match），产出每个候选成员的精确度评分，供与字段数量指标共同决定最佳匹配。

## Objective

按匹配精确度为 Union 候选成员打分
## Applicable Signals

- smart mode 匹配需要评估候选类型的匹配精确度
- 候选类型适用于所有类型而非仅模型/数据类/typed dict

## Contraindications

- 仅需按有效字段数量区分候选成员时

## Intervention Moves

- 对每个候选成员评估输入与其匹配的精确度
- 输出每个候选成员的匹配精确度评分

## Workflow Steps

- 确认当前处于 smart mode 的 Union 匹配场景
- 对每个候选成员评估输入匹配的精确度（exactness of the match）
- 记录每个候选成员的匹配精确度评分，作为选择最佳 Union 成员的指标之一

## Constraints

- 精确度指标适用于所有类型
- 该指标是 smart mode 两个指标之一，需与有效字段数量指标区分使用

## Cautions

- 精确度评分仅作为评分指标之一，不应单独替代字段数量指标

## Output Contract

- 每个候选成员的匹配精确度评分

## Triggers

- 需要比较输入与各候选类型的匹配精确程度
- 在 smart mode 下为 Union 候选成员排序或选择最佳匹配
