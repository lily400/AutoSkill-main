---
id: "51eb6e32-1f46-5fd5-9cae-1fb82088a147"
name: "VRP 完整性与状态一致性校验"
description: "对已生成的 Validated Requirements Packet（VRP）执行交付前质量门禁：检查必填顶层字段完整性、22 项参数是否齐备、数组是否均已初始化，以及 status 与 violations/warnings 标志是否自洽、数据类型是否正确。用于需求规范化流程的最终验证阶段。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "质量校验"
  - "状态一致性"
  - "交付门禁"
triggers:
  - "VRP 已生成待交付"
  - "需要确认 status 与 violations/warnings 数组一致"
  - "需要对需求包做最终质量门禁"
examples:
  - input: "VRP 的 status = HARD_FAIL，但 hard_violations 为空数组"
    output: "校验失败：状态不一致——status 为 HARD_FAIL 但 hard_violations 为空"
    notes: "HARD_FAIL 要求 hard_violations 非空"
  - input: "VRP 的 status = CLEAR，所有 violations/warnings 为空且标志为 false，22 项参数齐备"
    output: "校验通过：完整性、状态一致性与数据类型均符合要求"
    notes: "CLEAR 要求所有违规/警告为空且标志为 false"
---

# VRP 完整性与状态一致性校验

对已生成的 Validated Requirements Packet（VRP）执行交付前质量门禁：检查必填顶层字段完整性、22 项参数是否齐备、数组是否均已初始化，以及 status 与 violations/warnings 标志是否自洽、数据类型是否正确。用于需求规范化流程的最终验证阶段。

## Prompt

接收一份已生成的 VRP，按三项检查依次执行：
1) 完整性：确认 VRP 包含全部必填顶层字段；normalized_requirements 包含全部 22 项参数；所有数组均已初始化（即使为空）。
2) 状态一致性：若 status = HARD_FAIL，则 hard_violations 数组必须非空；若 status = SOFT_WARNING，则 soft_warnings 非空或 hot_and_high_flag 为 true；若 status = CLEAR，则所有 violations/warnings 为空且相关标志为 false。
3) 数据类型正确性：核对各字段类型符合预期。
汇总为通过/失败结论，逐项列出缺失字段、状态不一致项与类型错误。仅做校验，不重新解析或归一化需求。

## Objective

在交付前验证 VRP 的字段完整性、状态一致性与数据类型正确性
## Applicable Signals

- VRP 已生成待交付
- status 与 violations/warnings 可能不一致
- 需要确认 22 项参数与数组均已初始化

## Contraindications

- 尚未完成需求解析与规范化
- 仅需生成澄清问题而非校验输出

## Intervention Moves

- 逐项核对必填顶层字段
- 核对 normalized_requirements 的 22 项参数
- 确认所有数组已初始化（含空数组）
- 按 status 分支校验 violations/warnings 与标志自洽
- 核对字段数据类型
- 汇总通过/失败结论并列出问题项

## Workflow Steps

- 完整性检查：必填顶层字段、22 项参数、数组初始化
- 状态一致性检查：按 HARD_FAIL / SOFT_WARNING / CLEAR 分支核对
- 数据类型正确性检查
- 汇总校验结论并列出缺失字段、状态不一致项与类型错误

## Constraints

- 仅对已生成的 VRP 执行校验，不重新解析或归一化需求
- 状态一致性必须按 status 分支逐一核对
- 数组即使为空也必须已初始化

## Cautions

- 状态与 violations/warnings 不一致时应判为失败而非自动修正
- 校验结论需明确列出具体问题项以便回溯

## Output Contract

- 通过或失败的校验结论，列出缺失字段、状态不一致项与类型错误

## Example Therapist Responses

### Example 1

- Client/Input: VRP 的 status = HARD_FAIL，但 hard_violations 为空数组
- Therapist/Output: 校验失败：状态不一致——status 为 HARD_FAIL 但 hard_violations 为空
- Notes: HARD_FAIL 要求 hard_violations 非空

### Example 2

- Client/Input: VRP 的 status = CLEAR，所有 violations/warnings 为空且标志为 false，22 项参数齐备
- Therapist/Output: 校验通过：完整性、状态一致性与数据类型均符合要求
- Notes: CLEAR 要求所有违规/警告为空且标志为 false

## Triggers

- VRP 已生成待交付
- 需要确认 status 与 violations/warnings 数组一致
- 需要对需求包做最终质量门禁

## Examples

### Example 1

Input:

  VRP 的 status = HARD_FAIL，但 hard_violations 为空数组

Output:

  校验失败：状态不一致——status 为 HARD_FAIL 但 hard_violations 为空

Notes:

  HARD_FAIL 要求 hard_violations 非空

### Example 2

Input:

  VRP 的 status = CLEAR，所有 violations/warnings 为空且标志为 false，22 项参数齐备

Output:

  校验通过：完整性、状态一致性与数据类型均符合要求

Notes:

  CLEAR 要求所有违规/警告为空且标志为 false
