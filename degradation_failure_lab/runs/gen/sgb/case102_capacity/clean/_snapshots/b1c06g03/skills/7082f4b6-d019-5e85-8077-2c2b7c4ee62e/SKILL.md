---
id: "7082f4b6-d019-5e85-8077-2c2b7c4ee62e"
name: "有向边开放/关闭状态准入规则"
description: "依据边的 OPEN/CLOSED 状态与容量决定新车辆能否进入该边；已在该边上的车辆在无事故规则覆盖时继续行驶。用于每 tick 处理车辆进入边时的准入判定。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "边准入"
  - "状态约束"
  - "容量检查"
triggers:
  - "车辆请求进入某条边"
  - "需要判断边是否允许新车辆进入"
examples:
  - input: "车辆请求进入边 E1，E1 状态为 CLOSED"
    output: "拒绝进入：E1 为 CLOSED，不新增车辆"
    notes: "CLOSED 边禁止新车辆进入"
  - input: "车辆请求进入边 E2，E2 状态为 OPEN 且容量允许"
    output: "允许进入：E2 为 OPEN 且容量允许"
    notes: "OPEN 边在容量允许时准入"
---

# 有向边开放/关闭状态准入规则

依据边的 OPEN/CLOSED 状态与容量决定新车辆能否进入该边；已在该边上的车辆在无事故规则覆盖时继续行驶。用于每 tick 处理车辆进入边时的准入判定。

## Prompt

在每个 tick 处理车辆进入某条有向边时，先检查该边的状态：若为 OPEN 且容量允许，则允许新车辆进入；若为 CLOSED，则拒绝任何新车辆进入。对已在该边上的车辆，除非事故规则明确覆盖，否则让其继续行驶。输出明确的准入判定结果，并确保 CLOSED 边不出现新进入车辆。

## Objective

在每 tick 正确执行边状态准入约束，防止 CLOSED 边被新车辆进入
## Applicable Signals

- 车辆请求进入某条边
- 需要判断边是否允许新车辆进入

## Contraindications

- 车辆已在边上继续行驶的情形
- 事故规则明确覆盖该边行为时

## Intervention Moves

- 读取目标边的当前状态（OPEN/CLOSED）
- 若为 OPEN，进一步检查容量是否允许进入
- 若为 CLOSED，拒绝新车辆进入
- 对已在边上的车辆，在无事故规则覆盖时保持其继续行驶

## Workflow Steps

- 识别车辆请求进入的目标有向边
- 读取该边在当前 tick 的状态
- 若状态为 CLOSED，判定拒绝进入，不新增车辆
- 若状态为 OPEN，检查容量是否允许，允许则判定进入
- 对已在边上的车辆，除非事故规则覆盖，否则保持继续行驶
- 输出准入判定结果

## Constraints

- CLOSED 边不得有新车辆进入
- OPEN 边仅在容量允许时允许进入
- 已在该边上的车辆在无事故规则覆盖时继续行驶

## Cautions

- 事故规则可能覆盖边的默认行为，需优先检查
- 双向道路应作为两条独立有向边分别判定

## Output Contract

- 输出准入判定结果：允许进入或拒绝进入，并保持 CLOSED 边无新车辆

## Example Therapist Responses

### Example 1

- Client/Input: 车辆请求进入边 E1，E1 状态为 CLOSED
- Therapist/Output: 拒绝进入：E1 为 CLOSED，不新增车辆
- Notes: CLOSED 边禁止新车辆进入

### Example 2

- Client/Input: 车辆请求进入边 E2，E2 状态为 OPEN 且容量允许
- Therapist/Output: 允许进入：E2 为 OPEN 且容量允许
- Notes: OPEN 边在容量允许时准入

## Triggers

- 车辆请求进入某条边
- 需要判断边是否允许新车辆进入

## Examples

### Example 1

Input:

  车辆请求进入边 E1，E1 状态为 CLOSED

Output:

  拒绝进入：E1 为 CLOSED，不新增车辆

Notes:

  CLOSED 边禁止新车辆进入

### Example 2

Input:

  车辆请求进入边 E2，E2 状态为 OPEN 且容量允许

Output:

  允许进入：E2 为 OPEN 且容量允许

Notes:

  OPEN 边在容量允许时准入
