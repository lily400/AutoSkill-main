---
id: 285b3797-b241-5488-9989-4b221a7087f1
name: 安全关键条件标记与工程复核升级
description: 识别安全关键条件、附加标记并移交工程复核；安全标记本身不构成硬失败或扣留VRP。
version: 0.1.0
tags:
- 安全关键标记
- 工程复核
- 升级
- 需求校验
- 门控
triggers:
- 发现安全关键条件或需工程复核条目
examples:
- input: 场高超过6000英尺，其他硬约束满足
  output: 设置两个安全标记与警告；状态 SOFT_WARNING，随VRP交付复核。
---

# 安全关键条件标记与工程复核升级

识别安全关键条件、附加标记并移交工程复核；安全标记本身不构成硬失败或扣留VRP。

## Prompt

1. 检查安全关键条件；场高超过6000英尺或温度超过35°C时设置 hot_and_high_flag 与 safety_review_required 为 true，并添加工程审查警告。
2. 保留需求原值，随VRP交付标记，供PAA和工程团队专项复核。
3. 其他独立硬违规仍为 HARD_FAIL；仅有热高原标记或软警告时为 SOFT_WARNING。

## Objective

识别安全关键条件、附加标记并移交工程复核；安全标记本身不构成硬失败或扣留VRP。

## Applicable Signals

- 发现安全关键条件或需工程复核条目

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- 检查安全关键条件；场高超过6000英尺或温度超过35°C时设置 hot_and_high_flag 与 safety_review_required 为 true，并添加工程审查警告。
- 保留需求原值，随VRP交付标记，供PAA和工程团队专项复核。
- 其他独立硬违规仍为 HARD_FAIL；仅有热高原标记或软警告时为 SOFT_WARNING。

## Workflow Steps

- 检查安全关键条件；场高超过6000英尺或温度超过35°C时设置 hot_and_high_flag 与 safety_review_required 为 true，并添加工程审查警告。
- 保留需求原值，随VRP交付标记，供PAA和工程团队专项复核。
- 其他独立硬违规仍为 HARD_FAIL；仅有热高原标记或软警告时为 SOFT_WARNING。

## Constraints

- IVA只负责标记而不替代工程安全判断。
- 不得因热高原条件本身拒绝需求或扣留完整且合规的VRP。

## Cautions

- IVA只负责标记而不替代工程安全判断。
- 不得因热高原条件本身拒绝需求或扣留完整且合规的VRP。

## Output Contract

- 识别安全关键条件、附加标记并移交工程复核；安全标记本身不构成硬失败或扣留VRP。

## Triggers

- 发现安全关键条件或需工程复核条目

## Example Therapist Responses

### Example 1

- Client/Input: 场高超过6000英尺，其他硬约束满足
- Therapist/Output: 设置两个安全标记与警告；状态 SOFT_WARNING，随VRP交付复核。

## Examples

### Example 1

Input:

  场高超过6000英尺，其他硬约束满足

Output:

  设置两个安全标记与警告；状态 SOFT_WARNING，随VRP交付复核。
