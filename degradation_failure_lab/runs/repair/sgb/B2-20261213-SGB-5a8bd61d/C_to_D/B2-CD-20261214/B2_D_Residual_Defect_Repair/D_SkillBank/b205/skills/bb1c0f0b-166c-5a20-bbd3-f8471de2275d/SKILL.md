---
id: "bb1c0f0b-166c-5a20-bbd3-f8471de2275d"
name: "条件通过复核与再确认"
description: "当风险评分卡更新为条件通过（CONDITIONAL_PASS）时，记录复核人、复核时间与附加条件，并将条件转化为部署前必须验证的前置项，跟踪其验证状态。适用于风险评审中的条件复核环节。"
version: "0.1.0"
tags:
  - "风险评审"
  - "条件复核"
  - "前置条件验证"
  - "部署门禁"
triggers:
  - "评分卡更新为 CONDITIONAL_PASS"
  - "存在需验证的附加条件"
  - "部署前需确认条件是否满足"
examples:
  - input: "评分卡更新：reviewer=R4, time_utc=2025-05-21T12:08:59Z, verdict=CONDITIONAL_PASS, conditions=verify_messaging_redundancy=true"
    output: "复核记录：复核人 R4，复核时间 2025-05-21T12:08:59Z，条件 verify_messaging_redundancy=true，验证状态：待验证；部署前置条件未满足前不得放行"
    notes: "条件需在部署触发前完成验证"
---

# 条件通过复核与再确认

当风险评分卡更新为条件通过（CONDITIONAL_PASS）时，记录复核人、复核时间与附加条件，并将条件转化为部署前必须验证的前置项，跟踪其验证状态。适用于风险评审中的条件复核环节。

## Prompt

执行条件通过复核：1) 确认评分卡更新结论为 CONDITIONAL_PASS；2) 记录复核人标识、复核时间（UTC）与全部附加条件；3) 将每个附加条件转写为可验证的布尔型前置项；4) 在部署触发前逐项核验条件是否满足，并记录验证状态；5) 输出复核记录，明确条件未验证前不得视为无条件通过。

## Objective

将条件通过结论转化为可验证的前置条件并跟踪完成
## Applicable Signals

- 评分卡结论字段为 CONDITIONAL_PASS
- 复核记录中出现附加条件字段（如 verify_* = true）
- 部署动作发生在条件复核之后

## Contraindications

- 判定为直接通过或直接拒绝
- 无附加条件
- 评分卡尚未完成复核更新

## Intervention Moves

- 提取并记录复核人、复核时间与附加条件
- 将附加条件转写为可验证的前置项
- 在部署前逐项核验并记录验证状态
- 在复核记录中标注条件未满足时的阻断状态

## Workflow Steps

- 确认评分卡更新结论为 CONDITIONAL_PASS
- 记录复核人、复核时间（UTC）与全部附加条件
- 将每个附加条件转写为可验证的布尔型前置项
- 在部署触发前逐项核验条件并记录验证状态
- 输出复核记录并标注是否满足部署前置条件

## Constraints

- 条件未验证前不得视为无条件通过
- 复核记录必须包含复核人、时间与条件三项要素
- 附加条件须可验证，避免模糊表述

## Cautions

- 注意区分初始评分卡结论与更新后的复核结论，避免混用
- 条件验证状态需与部署动作时间顺序一致

## Output Contract

- 含复核人、复核时间、附加条件及验证状态的复核记录，明确条件是否已满足部署前置要求

## Example Therapist Responses

### Example 1

- Client/Input: 评分卡更新：reviewer=R4, time_utc=2025-05-21T12:08:59Z, verdict=CONDITIONAL_PASS, conditions=verify_messaging_redundancy=true
- Therapist/Output: 复核记录：复核人 R4，复核时间 2025-05-21T12:08:59Z，条件 verify_messaging_redundancy=true，验证状态：待验证；部署前置条件未满足前不得放行
- Notes: 条件需在部署触发前完成验证

## Triggers

- 评分卡更新为 CONDITIONAL_PASS
- 存在需验证的附加条件
- 部署前需确认条件是否满足

## Examples

### Example 1

Input:

  评分卡更新：reviewer=R4, time_utc=2025-05-21T12:08:59Z, verdict=CONDITIONAL_PASS, conditions=verify_messaging_redundancy=true

Output:

  复核记录：复核人 R4，复核时间 2025-05-21T12:08:59Z，条件 verify_messaging_redundancy=true，验证状态：待验证；部署前置条件未满足前不得放行

Notes:

  条件需在部署触发前完成验证
