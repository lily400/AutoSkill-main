---
id: "ccf84a62-df1c-514d-8440-47d8828febb6"
name: "Pydantic 联合类型验证模式选择"
description: "为 Pydantic 模型中的 Union 字段在 left-to-right、smart、discriminated 三种验证模式之间做出选择，并给出可落地的字段配置说明。适用于定义或审查含多个候选类型的字段，或现有 Union 验证行为不可预测、性能不足时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "validation"
  - "model_design"
triggers:
  - "需要定义含多个候选类型的字段"
  - "现有 Union 验证行为不可预测"
  - "Union 验证性能不足"
  - "审查 Pydantic 模型中的 Union 字段"
examples:
  - input: "某字段可能是多个结构之一，且各结构带有可区分的类型标识。"
    output: "选择 discriminated unions，依据判别器只验证对应成员，并配置判别字段。"
    notes: "更高效、更可预测。"
  - input: "字段候选类型简单且顺序明确，首个匹配即为期望结果。"
    output: "选择 left-to-right 模式，按顺序尝试并返回首个匹配。"
    notes: "最简单的方案。"
---

# Pydantic 联合类型验证模式选择

为 Pydantic 模型中的 Union 字段在 left-to-right、smart、discriminated 三种验证模式之间做出选择，并给出可落地的字段配置说明。适用于定义或审查含多个候选类型的字段，或现有 Union 验证行为不可预测、性能不足时。

## Prompt

针对给定的 Union 字段，先确认是否真的需要联合类型；若需要，按可预测性与性能优先的原则评估三种模式：left-to-right（按顺序尝试，返回首个匹配）、smart（按顺序尝试但会越过首个匹配寻找更优匹配，是多数联合验证的默认模式）、discriminated（依据判别器只尝试一个成员）。一般推荐 discriminated unions，因为其更高效且更可预测，能明确控制针对哪个成员进行验证。输出所选模式及对应字段配置说明。

## Objective

为给定 Union 字段选择并落地最合适的验证模式
## Applicable Signals

- 字段存在多个候选类型
- 联合验证结果与预期不符
- 需要控制联合成员的匹配顺序或匹配方式

## Contraindications

- 字段类型唯一、无联合需求

## Intervention Moves

- 确认是否必须使用联合类型
- 对比 left-to-right、smart、discriminated 三种模式的适用性
- 在可预测性与性能优先时优先选择 discriminated unions
- 给出所选模式对应的字段配置说明

## Workflow Steps

- 确认字段是否确实需要联合类型；若类型唯一则不应使用 Union。
- 评估 left-to-right 模式：按顺序尝试成员并返回首个匹配，适用于简单且顺序明确的场景。
- 评估 smart 模式：按顺序尝试但会越过首个匹配寻找更优匹配，是多数联合验证的默认模式。
- 评估 discriminated 模式：依据判别器只尝试一个成员，更高效、更可预测，可明确控制验证目标。
- 在无特殊约束时优先推荐 discriminated unions。
- 输出所选模式及对应字段配置说明。

## Constraints

- 仅在字段确实存在多个候选类型时使用本技能
- 选择模式时需同时考虑可预测性与性能
- 推荐 discriminated unions 时需说明其依赖判别器

## Cautions

- smart 模式可能越过首个匹配，导致结果与按顺序直觉不一致
- untagged unions 的可预测性与性能通常弱于 discriminated unions

## Output Contract

- 给出选定的验证模式（left-to-right / smart / discriminated）及对应字段配置说明，并说明选择理由。

## Example Therapist Responses

### Example 1

- Client/Input: 某字段可能是多个结构之一，且各结构带有可区分的类型标识。
- Therapist/Output: 选择 discriminated unions，依据判别器只验证对应成员，并配置判别字段。
- Notes: 更高效、更可预测。

### Example 2

- Client/Input: 字段候选类型简单且顺序明确，首个匹配即为期望结果。
- Therapist/Output: 选择 left-to-right 模式，按顺序尝试并返回首个匹配。
- Notes: 最简单的方案。

## Triggers

- 需要定义含多个候选类型的字段
- 现有 Union 验证行为不可预测
- Union 验证性能不足
- 审查 Pydantic 模型中的 Union 字段

## Examples

### Example 1

Input:

  某字段可能是多个结构之一，且各结构带有可区分的类型标识。

Output:

  选择 discriminated unions，依据判别器只验证对应成员，并配置判别字段。

Notes:

  更高效、更可预测。

### Example 2

Input:

  字段候选类型简单且顺序明确，首个匹配即为期望结果。

Output:

  选择 left-to-right 模式，按顺序尝试并返回首个匹配。

Notes:

  最简单的方案。
