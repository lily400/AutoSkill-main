---
id: "f7437825-178c-5200-a00e-0862d1237d0b"
name: "Union 有效字段数量评分"
description: "在 Pydantic smart mode 的 Union 匹配中，统计候选模型、数据类或 TypedDict 的有效字段数量，作为选择最佳 Union 成员的评分指标之一。当候选成员具有字段结构且需要比较匹配度时使用。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "smart_mode"
  - "validation"
triggers:
  - "候选成员为模型、数据类或 TypedDict 且需比较匹配度"
  - "smart mode 下需要为 Union 候选成员打分"
---

# Union 有效字段数量评分

在 Pydantic smart mode 的 Union 匹配中，统计候选模型、数据类或 TypedDict 的有效字段数量，作为选择最佳 Union 成员的评分指标之一。当候选成员具有字段结构且需要比较匹配度时使用。

## Prompt

针对 Union 的每个候选成员，若其为模型、数据类或 TypedDict，统计其有效字段数量作为评分指标；结合精确度指标共同判断最佳匹配。对无字段概念的标量或简单类型不适用此指标。

## Objective

按有效字段数量为 Union 候选成员打分
## Applicable Signals

- 候选成员为模型、数据类或 TypedDict
- 需要比较多个 Union 成员的匹配度

## Contraindications

- 候选成员为标量或简单类型，无字段概念

## Intervention Moves

- 识别候选成员是否为模型、数据类或 TypedDict
- 统计每个候选成员的有效字段数量
- 将有效字段数量作为评分指标之一参与最佳匹配判断

## Workflow Steps

- 确认 Union 处于 smart mode 匹配场景
- 对每个候选成员判断是否具有字段结构（模型、数据类、TypedDict）
- 对具有字段结构的候选统计有效字段数量
- 将有效字段数量评分与精确度指标结合，选出最佳匹配成员

## Constraints

- 仅对模型、数据类或 TypedDict 等具有字段概念的候选成员应用此指标
- 该指标是 smart mode 两个指标之一，需与精确度指标配合使用

## Cautions

- 对无字段概念的标量或简单类型不应套用有效字段数量评分

## Output Contract

- 每个候选成员的有效字段数量评分，用于与精确度指标共同确定最佳 Union 成员

## Triggers

- 候选成员为模型、数据类或 TypedDict 且需比较匹配度
- smart mode 下需要为 Union 候选成员打分
