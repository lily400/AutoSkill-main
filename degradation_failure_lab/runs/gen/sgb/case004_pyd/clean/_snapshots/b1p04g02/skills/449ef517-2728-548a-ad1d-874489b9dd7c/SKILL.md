---
id: "449ef517-2728-548a-ad1d-874489b9dd7c"
name: "Union 智能模式最佳匹配选择"
description: "在 Pydantic Union 校验中使用 smart mode 算法，依据有效字段数量与匹配精确度两个指标为输入选择最佳成员类型。适用于需要按输入内容自动路由到最合适 Union 成员的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "smart_mode"
  - "validation"
triggers:
  - "需要校验 Union 类型且希望自动选择最合适成员"
  - "输入可能匹配多个 Union 成员需要择优"
---

# Union 智能模式最佳匹配选择

在 Pydantic Union 校验中使用 smart mode 算法，依据有效字段数量与匹配精确度两个指标为输入选择最佳成员类型。适用于需要按输入内容自动路由到最合适 Union 成员的场景。

## Prompt

当 Union 校验需要自动择优时，按 smart mode 算法评估各成员：先比较有效字段数量（适用于 models、dataclasses、typed dicts），再比较匹配精确度（适用于所有类型），据此选定最佳匹配成员并据此完成校验。

## Objective

为 Union 输入选出最佳匹配成员类型
## Applicable Signals

- Union 校验存在多个可能匹配的成员
- 需要按输入内容自动路由到最合适成员

## Contraindications

- 需要严格按声明顺序尝试成员（left-to-right 模式）
- 已使用 discriminated union 明确区分成员

## Intervention Moves

- 统计各成员的有效字段数量（针对 models、dataclasses、typed dicts）
- 评估各成员的匹配精确度（针对所有类型）
- 综合两个指标选定最佳匹配成员

## Workflow Steps

- 确认当前 Union 校验采用 smart mode 而非 left-to-right 模式
- 对每个候选成员计算有效字段数量
- 对每个候选成员评估匹配精确度
- 综合两项指标选出最佳匹配成员
- 以选定成员完成校验

## Constraints

- 仅在 smart mode 下使用本匹配决策
- 有效字段数量指标仅适用于 models、dataclasses、typed dicts
- 匹配精确度指标适用于所有类型

## Cautions

- 若已使用 discriminated union，应改用判别式路由而非 smart mode 择优

## Output Contract

- 选定一个最佳匹配的 Union 成员类型并据此完成校验

## Triggers

- 需要校验 Union 类型且希望自动选择最合适成员
- 输入可能匹配多个 Union 成员需要择优
