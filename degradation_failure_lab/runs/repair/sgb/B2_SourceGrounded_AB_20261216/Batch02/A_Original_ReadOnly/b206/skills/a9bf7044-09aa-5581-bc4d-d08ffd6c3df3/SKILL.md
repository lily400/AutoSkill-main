---
id: "a9bf7044-09aa-5581-bc4d-d08ffd6c3df3"
name: "需求验证状态一致性校验"
description: "在输出验证需求包（VRP）前，按 validation_status 的取值强制校验 hard_violations、soft_warnings、hot_and_high_flag 等标志字段的逻辑一致性，并确认 normalized_requirements 覆盖全部 22 个参数，确保输出结构自洽。适用于输出前的一致性检查环节。"
version: "0.1.0"
tags:
  - "输出校验"
  - "规则一致性检查"
  - "validation_status"
  - "验证需求包"
triggers:
  - "即将输出验证需求包"
  - "validation_status 已确定但标志字段待填"
  - "输出前一致性检查环节"
---

# 需求验证状态一致性校验

在输出验证需求包（VRP）前，按 validation_status 的取值强制校验 hard_violations、soft_warnings、hot_and_high_flag 等标志字段的逻辑一致性，并确认 normalized_requirements 覆盖全部 22 个参数，确保输出结构自洽。适用于输出前的一致性检查环节。

## Prompt

在验证需求包即将输出时执行本校验：
1. 确认 validation_status 取值属于三个合法值之一。
2. 按状态分支校验标志字段：HARD_FAIL 时 hard_violations 必须非空；SOFT_WARNING 时 soft_warnings 非空或 hot_and_high_flag 为 true；CLEAR 时所有标志数组为空且布尔标志为 false。
3. 确认 normalized_requirements 包含全部 22 个参数（即使取值为 flexible）。
4. 任一条件不满足则修正字段或回退状态判定，不得直接输出。
5. 全部通过后交付验证需求包。

## Objective

确保 validation_status 与 hard_violations、soft_warnings、hot_and_high_flag 等字段逻辑一致
## Applicable Signals

- 即将输出验证需求包
- validation_status 已确定但标志字段待填

## Contraindications

- 尚未完成可行性验证
- 仅做输入解析阶段

## Intervention Moves

- 校验 validation_status 是否为三个合法值之一
- 按状态分支校验 hard_violations、soft_warnings、hot_and_high_flag 的一致性
- 确认 normalized_requirements 覆盖全部 22 个参数
- 不满足时修正字段或回退状态判定后再输出

## Workflow Steps

- 确认 validation_status 属于三个合法值之一
- 若 status = HARD_FAIL，检查 hard_violations 非空
- 若 status = SOFT_WARNING，检查 soft_warnings 非空或 hot_and_high_flag = true
- 若 status = CLEAR，检查所有标志数组为空且布尔标志为 false
- 检查 normalized_requirements 包含全部 22 个参数（含 flexible 取值）
- 全部通过后输出验证需求包；否则修正后重检

## Constraints

- validation_status 只能取三个合法值之一
- HARD_FAIL 时 hard_violations 必须非空
- SOFT_WARNING 时 soft_warnings 非空或 hot_and_high_flag 为 true
- CLEAR 时所有标志数组为空且布尔标志为 false
- normalized_requirements 必须包含全部 22 个参数

## Cautions

- 状态与标志字段冲突时应回退状态判定而非强行填充标志
- 参数缺失不得以省略方式通过校验

## Output Contract

- 通过一致性校验的验证需求包输出：validation_status 合法，标志字段与状态逻辑一致，normalized_requirements 覆盖全部 22 个参数。

## Triggers

- 即将输出验证需求包
- validation_status 已确定但标志字段待填
- 输出前一致性检查环节
