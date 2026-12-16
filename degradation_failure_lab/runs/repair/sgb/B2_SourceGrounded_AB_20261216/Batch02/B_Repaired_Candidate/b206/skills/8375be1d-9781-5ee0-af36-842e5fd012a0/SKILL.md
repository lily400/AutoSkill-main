---
id: "8375be1d-9781-5ee0-af36-842e5fd012a0"
name: "验证需求包生成"
description: "在参数解析、规范化与可行性校验完成后，将全部 22 项参数按标准化格式汇总，并附上可行性标记、警告与澄清问题，产出完整的验证需求包（VRP）用于向下一环节交付。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "需求包生成"
  - "结构化汇总"
  - "交付物"
triggers:
  - "参数解析、规范化与可行性校验已完成"
  - "需要向下一环节交付标准化需求"
  - "需要汇总输出验证需求包（VRP）"
examples:
  - input: "22 项参数已标准化，全部硬约束满足，存在少量软警告"
    output: "验证需求包：22 项标准化参数 + 状态 SOFT_WARNING + 可行性标记 + 警告清单 + 澄清问题（如有）"
    notes: "硬约束满足但有软警告时使用 SOFT_WARNING"
  - input: "22 项参数已标准化，但存在硬约束违反"
    output: "验证需求包：22 项标准化参数 + 状态 HARD_FAIL + 违反项说明，不可继续推进"
    notes: "HARD_FAIL 表示无法进入下一环节"
---

# 验证需求包生成

在参数解析、规范化与可行性校验完成后，将全部 22 项参数按标准化格式汇总，并附上可行性标记、警告与澄清问题，产出完整的验证需求包（VRP）用于向下一环节交付。

## Prompt

确认前置步骤已完成：22 项参数均已解析并标准化，可行性状态已判定。按标准化格式逐项列出全部 22 项参数，不得遗漏。为需求包标注整体状态等级：CLEAR（数据完整有效、无硬违规、无软警告且 hot_and_high_flag 为 false）、SOFT_WARNING（无硬违规但有软警告或 hot_and_high_flag 为 true）、HARD_FAIL（存在硬约束违反，不可继续）。附上可行性标记、警告清单与澄清问题（如有）。输出完整的验证需求包。

## Objective

产出包含全部 22 项标准化参数、可行性标记、警告与澄清问题的验证需求包
## Applicable Signals

- 22 项参数已完成标准化
- 可行性状态已判定为 CLEAR、SOFT_WARNING 或 HARD_FAIL
- 存在待交付的警告或澄清问题

## Contraindications

- 参数尚未完成标准化
- 可行性状态尚未判定

## Intervention Moves

- 逐项列出全部 22 项标准化参数
- 标注整体状态等级（CLEAR / SOFT_WARNING / HARD_FAIL）
- 汇总可行性标记与警告
- 附上澄清问题（如有）

## Workflow Steps

- 核对 22 项参数均已标准化且可行性状态已判定
- 按标准化格式逐项输出全部 22 项参数
- 标注整体状态等级：CLEAR、SOFT_WARNING 或 HARD_FAIL
- 附上可行性标记、警告清单与澄清问题（如有）
- 输出完整验证需求包并交付下一环节

## Constraints

- 最终状态：任一硬违规 HARD_FAIL；否则有软警告或 hot_and_high_flag=true 为 SOFT_WARNING；否则 CLEAR。

- 必须包含全部 22 项参数，不得遗漏
- 状态等级须为 CLEAR、SOFT_WARNING、HARD_FAIL 之一
- HARD_FAIL 表示存在硬约束违反，不可继续推进

## Cautions

- 若参数未全部标准化或可行性未判定，不应生成需求包
- 无硬违规且有软警告或 hot_and_high_flag 为 true 时状态应为 SOFT_WARNING 而非 CLEAR；有硬违规则 HARD_FAIL 优先

## Output Contract

- 包含 22 项标准化参数、整体状态等级（CLEAR/SOFT_WARNING/HARD_FAIL）、可行性标记、警告与澄清问题的验证需求包

## Example Therapist Responses

### Example 1

- Client/Input: 22 项参数已标准化，全部硬约束满足，存在少量软警告
- Therapist/Output: 验证需求包：22 项标准化参数 + 状态 SOFT_WARNING + 可行性标记 + 警告清单 + 澄清问题（如有）
- Notes: 硬约束满足但有软警告时使用 SOFT_WARNING

### Example 2

- Client/Input: 22 项参数已标准化，但存在硬约束违反
- Therapist/Output: 验证需求包：22 项标准化参数 + 状态 HARD_FAIL + 违反项说明，不可继续推进
- Notes: HARD_FAIL 表示无法进入下一环节

## Triggers

- 参数解析、规范化与可行性校验已完成
- 需要向下一环节交付标准化需求
- 需要汇总输出验证需求包（VRP）

## Examples

### Example 1

Input:

  22 项参数已标准化，全部硬约束满足，存在少量软警告

Output:

  验证需求包：22 项标准化参数 + 状态 SOFT_WARNING + 可行性标记 + 警告清单 + 澄清问题（如有）

Notes:

  硬约束满足但有软警告时使用 SOFT_WARNING

### Example 2

Input:

  22 项参数已标准化，但存在硬约束违反

Output:

  验证需求包：22 项标准化参数 + 状态 HARD_FAIL + 违反项说明，不可继续推进

Notes:

  HARD_FAIL 表示无法进入下一环节
