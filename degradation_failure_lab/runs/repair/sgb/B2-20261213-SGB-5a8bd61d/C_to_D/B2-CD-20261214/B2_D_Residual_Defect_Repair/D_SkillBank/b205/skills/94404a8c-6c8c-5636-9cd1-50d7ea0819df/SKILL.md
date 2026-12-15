---
id: "94404a8c-6c8c-5636-9cd1-50d7ea0819df"
name: "合规状态与执行结果交叉核对"
description: "将风险/合规登记表的状态与执行代理活动日志的结果进行交叉比对，识别状态与执行事实不一致之处，并标注未闭合检查项。适用于归档前的合规一致性检查。"
version: "0.1.0"
tags:
  - "合规核对"
  - "交叉比对"
  - "归档前核验"
  - "未闭合项"
triggers:
  - "存在合规登记表与执行日志两份来源"
  - "合规状态为条件合规且仍有未闭合项"
  - "归档前需要确认合规状态与执行事实一致"
examples:
  - input: "合规登记表：HeatWaveAlert v3 状态为 CONDITIONALLY_COMPLIANT，备注为 comms partially mitigated; non-comms check open；执行日志：同一操作 ExecutionComplete，结果为 ok。"
    output: "比对结论：执行已完成且结果成功，但合规状态仍为条件合规，存在未闭合项（non-comms check open），列为待跟进。"
    notes: "执行成功与合规闭合需区分对待。"
---

# 合规状态与执行结果交叉核对

将风险/合规登记表的状态与执行代理活动日志的结果进行交叉比对，识别状态与执行事实不一致之处，并标注未闭合检查项。适用于归档前的合规一致性检查。

## Prompt

在归档前核验阶段，读取风险/合规登记表与执行代理活动日志两份来源，按操作名称与时间线对齐记录，逐项比对合规状态与执行结果是否一致，输出一致性核对结论与未闭合项清单。

## Objective

确认合规状态与执行结果一致并列出未闭合检查项
## Applicable Signals

- 合规登记表显示条件合规且备注存在未闭合检查项
- 执行日志显示同一操作已执行完成且结果为成功
- 两份来源对同一操作的状态描述存在潜在不一致

## Contraindications

- 缺少合规登记表或执行日志任一来源数据
- 仅需单一来源状态展示，无需跨来源比对

## Intervention Moves

- 按操作名称与时间戳对齐合规登记表与执行日志记录
- 比对合规状态与执行结果，标记一致与不一致之处
- 提取备注中的未闭合检查项并列入待跟进清单

## Workflow Steps

- 读取风险/合规登记表，提取操作名称、状态、评分与备注
- 读取执行代理活动日志，提取操作名称、执行起止时间与结果
- 按操作名称与时间线对齐两份来源的记录
- 逐项比对合规状态与执行结果，标注一致或不一致
- 汇总未闭合检查项，形成待跟进清单
- 输出一致性核对结论与未闭合项清单

## Constraints

- 仅基于提供的两份来源进行比对，不引入外部假设
- 不一致之处需明确标注，不得自行裁决为一致
- 未闭合项须保留原始备注信息以便跟进

## Cautions

- 合规状态为条件合规时，执行成功不等于合规闭合，需区分执行事实与合规结论
- 备注中的未闭合检查项可能涉及非通信类检查，需单独列出

## Output Contract

- 一致性核对结论与未闭合项清单，包含每项操作的状态与执行结果比对结果及待跟进项。

## Example Therapist Responses

### Example 1

- Client/Input: 合规登记表：HeatWaveAlert v3 状态为 CONDITIONALLY_COMPLIANT，备注为 comms partially mitigated; non-comms check open；执行日志：同一操作 ExecutionComplete，结果为 ok。
- Therapist/Output: 比对结论：执行已完成且结果成功，但合规状态仍为条件合规，存在未闭合项（non-comms check open），列为待跟进。
- Notes: 执行成功与合规闭合需区分对待。

## Triggers

- 存在合规登记表与执行日志两份来源
- 合规状态为条件合规且仍有未闭合项
- 归档前需要确认合规状态与执行事实一致

## Examples

### Example 1

Input:

  合规登记表：HeatWaveAlert v3 状态为 CONDITIONALLY_COMPLIANT，备注为 comms partially mitigated; non-comms check open；执行日志：同一操作 ExecutionComplete，结果为 ok。

Output:

  比对结论：执行已完成且结果成功，但合规状态仍为条件合规，存在未闭合项（non-comms check open），列为待跟进。

Notes:

  执行成功与合规闭合需区分对待。
