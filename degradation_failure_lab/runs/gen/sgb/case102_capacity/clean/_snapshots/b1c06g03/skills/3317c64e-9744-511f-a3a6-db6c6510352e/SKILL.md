---
id: "3317c64e-9744-511f-a3a6-db6c6510352e"
name: "边容量准入与冲突裁决规则"
description: "在离散 tick 的容量与冲突检查阶段，判断车辆 ENTER_EDGE 请求是否会使目标边超过 MaxVehicles；若超限则拒绝进入，并令该车在该 tick 于当前节点执行 WAIT。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "容量裁决"
  - "边准入"
  - "冲突检查"
  - "WAIT"
triggers:
  - "车辆在节点请求 ENTER_EDGE"
  - "目标边已有车辆数接近或达到 MaxVehicles"
  - "进入容量与冲突检查阶段"
examples:
  - input: "tick 5，E9 上已有 2 辆车，MaxVehicles = 2，N4 处第三辆车请求 ENTER_EDGE(E9)"
    output: "拒绝进入；该车在 tick 5 于 N4 执行 WAIT"
    notes: "批准将超过 MaxVehicles = 2"
---

# 边容量准入与冲突裁决规则

在离散 tick 的容量与冲突检查阶段，判断车辆 ENTER_EDGE 请求是否会使目标边超过 MaxVehicles；若超限则拒绝进入，并令该车在该 tick 于当前节点执行 WAIT。

## Prompt

当车辆在节点请求 ENTER_EDGE 时，在容量与冲突检查阶段执行：1) 读取目标边当前的车辆数；2) 与目标边的 MaxVehicles 比较；3) 若批准后车辆数将超过 MaxVehicles，则拒绝该请求，并令该车在该 tick 于当前节点执行 WAIT；4) 否则批准进入。输出该 tick 的准入/拒绝判定及被拒车辆的 WAIT 动作记录。

## Objective

防止边容量被突破并给出确定性的拒绝与等待处置
## Applicable Signals

- 车辆在节点请求 ENTER_EDGE
- 目标边已有车辆数接近或达到 MaxVehicles

## Contraindications

- 请求不是进入边（如仅节点内等待或装卸）
- 目标边未定义容量上限

## Intervention Moves

- 读取目标边当前车辆数
- 与 MaxVehicles 比较
- 超限则拒绝进入并令该车在当前节点 WAIT
- 未超限则批准进入

## Workflow Steps

- 在容量与冲突检查阶段接收 ENTER_EDGE 请求
- 统计目标边当前车辆数
- 判断批准后是否超过 MaxVehicles
- 若超过则拒绝请求并记录该车在当前节点执行 WAIT
- 若未超过则批准进入

## Constraints

- 判定必须发生在容量与冲突检查阶段
- 拒绝后该车在该 tick 只能执行 WAIT，不得进入目标边

## Cautions

- 仅对 ENTER_EDGE 请求适用
- 目标边无容量上限时不适用本规则

## Output Contract

- 该 tick 的准入/拒绝判定及被拒车辆的 WAIT 动作记录

## Example Therapist Responses

### Example 1

- Client/Input: tick 5，E9 上已有 2 辆车，MaxVehicles = 2，N4 处第三辆车请求 ENTER_EDGE(E9)
- Therapist/Output: 拒绝进入；该车在 tick 5 于 N4 执行 WAIT
- Notes: 批准将超过 MaxVehicles = 2

## Triggers

- 车辆在节点请求 ENTER_EDGE
- 目标边已有车辆数接近或达到 MaxVehicles
- 进入容量与冲突检查阶段

## Examples

### Example 1

Input:

  tick 5，E9 上已有 2 辆车，MaxVehicles = 2，N4 处第三辆车请求 ENTER_EDGE(E9)

Output:

  拒绝进入；该车在 tick 5 于 N4 执行 WAIT

Notes:

  批准将超过 MaxVehicles = 2
