---
id: "44ade46b-ac15-5d4e-b4f1-4113473f7abe"
name: "封路事件准入控制"
description: "当 CLOSE_EDGE 事件处于活动状态时，对受影响边执行准入约束：允许已在边上的车辆继续行驶，但禁止任何新车辆进入该边。用于车辆进入边判定阶段的事件处理。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "事件处理"
  - "准入约束"
  - "封路"
triggers:
  - "CLOSE_EDGE 事件处于活动状态"
  - "车辆尝试进入受影响边"
examples:
  - input: "CLOSE_EDGE 事件在受影响边上处于活动状态，一辆新车辆尝试进入该边"
    output: "拒绝该车辆进入，记录被拒绝车辆，边保持封路状态"
    notes: "已在边上的车辆继续正常行驶"
---

# 封路事件准入控制

当 CLOSE_EDGE 事件处于活动状态时，对受影响边执行准入约束：允许已在边上的车辆继续行驶，但禁止任何新车辆进入该边。用于车辆进入边判定阶段的事件处理。

## Prompt

在车辆尝试进入某条边时，先检查该边是否存在活动的 CLOSE_EDGE 事件。若存在，则拒绝新车辆进入并记录被拒绝的车辆；已在边上的车辆不受影响，继续正常行驶。若事件类型为 REDUCE_CAPACITY 或事件未生效/已结束，则不适用本规则。

## Objective

在封路期间阻止新车辆进入受影响边
## Applicable Signals

- CLOSE_EDGE 事件处于活动状态
- 车辆尝试进入受影响边

## Contraindications

- 事件类型为 REDUCE_CAPACITY
- 事件未生效或已结束

## Intervention Moves

- 检查受影响边是否存在活动的 CLOSE_EDGE 事件
- 拒绝新车辆进入该边并记录被拒绝车辆
- 允许已在边上的车辆继续正常行驶

## Workflow Steps

- 在车辆进入边判定时，确认目标边是否存在活动的 CLOSE_EDGE 事件
- 若存在活动 CLOSE_EDGE 事件，拒绝新车辆进入该边
- 记录被拒绝进入的车辆
- 对已在边上的车辆不做干预，允许其继续正常行驶

## Constraints

- 仅在 CLOSE_EDGE 事件活动期间生效
- 不得阻止已在边上的车辆继续行驶

## Cautions

- 不要将本规则应用于 REDUCE_CAPACITY 事件，容量削减由其他规则处理
- 事件结束后应恢复正常准入

## Output Contract

- 被拒绝进入的车辆记录与边通行状态

## Example Therapist Responses

### Example 1

- Client/Input: CLOSE_EDGE 事件在受影响边上处于活动状态，一辆新车辆尝试进入该边
- Therapist/Output: 拒绝该车辆进入，记录被拒绝车辆，边保持封路状态
- Notes: 已在边上的车辆继续正常行驶

## Triggers

- CLOSE_EDGE 事件处于活动状态
- 车辆尝试进入受影响边

## Examples

### Example 1

Input:

  CLOSE_EDGE 事件在受影响边上处于活动状态，一辆新车辆尝试进入该边

Output:

  拒绝该车辆进入，记录被拒绝车辆，边保持封路状态

Notes:

  已在边上的车辆继续正常行驶
