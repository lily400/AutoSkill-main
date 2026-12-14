---
id: "0182befc-d408-51e7-84ee-12907a552e0c"
name: "边开闭状态准入规则"
description: "依据边的 OPEN/CLOSED 状态判定新车辆能否进入该边：OPEN 且容量允许时可进入，CLOSED 时禁止新车辆进入；已在边上的车辆不受此规则影响。用于每 tick 的车辆准入判定。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "车辆准入"
  - "边状态"
  - "OPEN/CLOSED"
  - "每tick更新"
triggers:
  - "车辆尝试进入某条边时"
  - "需要判定边是否允许新车辆进入"
  - "每 tick 车辆准入判定"
examples:
  - input: "边状态为 CLOSED，有车辆尝试进入"
    output: "禁止新车辆进入"
    notes: "已在边上的车辆不受影响"
  - input: "边状态为 OPEN 且容量允许，有车辆尝试进入"
    output: "允许新车辆进入"
---

# 边开闭状态准入规则

依据边的 OPEN/CLOSED 状态判定新车辆能否进入该边：OPEN 且容量允许时可进入，CLOSED 时禁止新车辆进入；已在边上的车辆不受此规则影响。用于每 tick 的车辆准入判定。

## Prompt

对每条被车辆尝试进入的边，读取其当前状态。若状态为 OPEN 且容量允许，则允许新车辆进入；若状态为 CLOSED，则禁止任何新车辆进入。不要用本规则判定已在边上的车辆是否继续移动，该情形由其他规则处理。输出每条边的准入判定结果。

## Objective

依据边状态正确判定新车辆是否可进入
## Applicable Signals

- 车辆尝试进入某条边
- 需要判定边是否允许新车辆进入

## Contraindications

- 判定已在边上的车辆是否继续移动（由其他规则处理）
- 非准入判定场景

## Intervention Moves

- 读取边的当前状态（OPEN 或 CLOSED）
- OPEN 时结合容量条件判定是否允许进入
- CLOSED 时直接判定禁止新车辆进入

## Workflow Steps

- 获取目标边的当前状态。
- 若状态为 CLOSED，判定禁止新车辆进入。
- 若状态为 OPEN，检查容量是否允许，允许则判定可进入。
- 输出该边的准入判定结果。

## Constraints

- CLOSED 状态下不得允许任何新车辆进入
- OPEN 状态下仍需满足容量条件才可进入
- 本规则不改变已在边上车辆的行驶状态

## Cautions

- 已在边上的车辆继续移动不受本规则约束，除非事件规则另有规定
- 容量判定需与容量规则配合，本规则仅负责状态层面的准入

## Output Contract

- 对每条边给出是否允许新车辆进入的判定结果

## Example Therapist Responses

### Example 1

- Client/Input: 边状态为 CLOSED，有车辆尝试进入
- Therapist/Output: 禁止新车辆进入
- Notes: 已在边上的车辆不受影响

### Example 2

- Client/Input: 边状态为 OPEN 且容量允许，有车辆尝试进入
- Therapist/Output: 允许新车辆进入

## Triggers

- 车辆尝试进入某条边时
- 需要判定边是否允许新车辆进入
- 每 tick 车辆准入判定

## Examples

### Example 1

Input:

  边状态为 CLOSED，有车辆尝试进入

Output:

  禁止新车辆进入

Notes:

  已在边上的车辆不受影响

### Example 2

Input:

  边状态为 OPEN 且容量允许，有车辆尝试进入

Output:

  允许新车辆进入
