---
id: "514f0955-b0b3-505f-a986-f1c89e7f92eb"
name: "Union 验证错误聚合"
description: "当 Union 的所有成员均验证失败时，收集并返回全部成员的错误信息，用于诊断与调用方反馈。适用于需要完整错误集合而非仅首个错误的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "error_aggregation"
  - "error_reporting"
triggers:
  - "所有 Union 成员均验证失败"
  - "需要向调用方提供完整错误集合"
---

# Union 验证错误聚合

当 Union 的所有成员均验证失败时，收集并返回全部成员的错误信息，用于诊断与调用方反馈。适用于需要完整错误集合而非仅首个错误的场景。

## Prompt

在 Union 验证流程中，当所有成员均验证失败时，聚合每个成员的验证错误并一次性返回完整错误集合，而不是只返回首个错误。

## Objective

聚合所有 Union 成员的验证失败错误
## Applicable Signals

- Union 各成员依次尝试后均未通过验证
- 调用方需要完整错误报告以定位问题

## Contraindications

- 已有任一成员验证成功时
- 仅需返回首个错误时

## Intervention Moves

- 按成员顺序收集每个成员的验证错误
- 将所有成员错误合并为单一聚合错误列表返回

## Workflow Steps

- 依次尝试 Union 各成员验证
- 确认所有成员均验证失败
- 收集每个成员的验证错误
- 返回包含各成员错误的聚合错误列表

## Constraints

- 仅在全部成员验证失败时触发聚合
- 不得在存在成功成员时返回错误集合

## Cautions

- 聚合错误可能较大，需保持结构清晰便于诊断

## Output Contract

- 返回包含各成员错误的聚合错误列表

## Triggers

- 所有 Union 成员均验证失败
- 需要向调用方提供完整错误集合
