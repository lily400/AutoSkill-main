---
id: "562c831e-d3b6-571b-a82c-821775264b3c"
name: "容量折减下边容量计算与准入判定"
description: "当容量折减事件生效时，按基线车道容量乘以容量系数并向下取整得到边有效最大车辆数，并在容量与冲突检查阶段据此批准或拒绝 ENTER_EDGE 请求。"
version: "0.1.0"
tags:
  - "容量折减"
  - "边容量"
  - "准入判定"
  - "ENTER_EDGE"
  - "交通仿真"
triggers:
  - "存在生效中的容量折减事件且需判定边是否可再接纳车辆"
  - "车辆在节点请求 ENTER_EDGE 且目标边已有车辆"
examples:
  - input: "边基线 LaneCount = 2，CapacityPerLane = 2，容量折减事件 CapacityMultiplier = 0.5，事件生效期间该边已有 2 辆车，第三辆车在节点请求 ENTER_EDGE。"
    output: "基线 MaxVehicles = 4，有效 MaxVehicles = floor(4 × 0.5) = 2；批准进入将超过 2，故拒绝 ENTER_EDGE，车辆该 tick 在节点执行 WAIT。"
    notes: "折减容量仅在事件生效 tick 区间内适用"
---

# 容量折减下边容量计算与准入判定

当容量折减事件生效时，按基线车道容量乘以容量系数并向下取整得到边有效最大车辆数，并在容量与冲突检查阶段据此批准或拒绝 ENTER_EDGE 请求。

## Prompt

在容量与冲突检查阶段，先确认目标边存在生效中的容量折减事件且当前 tick 落在其生效区间内；用基线 MaxVehicles（LaneCount × CapacityPerLane）乘以事件的 CapacityMultiplier 并向下取整，得到该 tick 的有效 MaxVehicles；再比较目标边当前车辆数与有效 MaxVehicles，若批准进入会超过有效 MaxVehicles 则拒绝 ENTER_EDGE，车辆在该 tick 于节点执行 WAIT；否则批准进入。输出有效 MaxVehicles 与准入结论。

## Objective

在容量折减事件生效期间正确计算边有效容量并据此裁决进入请求
## Applicable Signals

- 目标边存在生效中的容量折减事件
- 当前 tick 位于事件生效区间内
- 车辆在节点发起 ENTER_EDGE 请求
- 目标边已有车辆占用

## Contraindications

- 无容量折减事件生效时按基线容量处理，不适用本技能
- 事件已过期或当前 tick 不在其生效区间内时不应套用折减容量

## Intervention Moves

- 确认事件生效区间覆盖当前 tick
- 计算基线 MaxVehicles = LaneCount × CapacityPerLane
- 有效 MaxVehicles = floor(基线 MaxVehicles × CapacityMultiplier)
- 比较目标边当前车辆数与有效 MaxVehicles
- 批准或拒绝 ENTER_EDGE，拒绝时该 tick 执行 WAIT

## Workflow Steps

- 确认目标边存在生效中的容量折减事件且当前 tick 在其生效区间内
- 读取基线 LaneCount 与 CapacityPerLane，计算基线 MaxVehicles
- 将基线 MaxVehicles 乘以 CapacityMultiplier 并向下取整，得到有效 MaxVehicles
- 统计目标边当前车辆数
- 若批准进入会超过有效 MaxVehicles，则拒绝 ENTER_EDGE，车辆该 tick 在节点执行 WAIT；否则批准进入
- 输出有效 MaxVehicles 与准入结论

## Constraints

- 有效 MaxVehicles 必须向下取整
- 仅在容量与冲突检查阶段进行该裁决
- 拒绝进入时车辆在该 tick 于节点执行 WAIT

## Cautions

- 折减容量仅在事件生效 tick 区间内适用，区间外应回到基线容量
- 需先确认事件确实作用于目标边

## Output Contract

- 给出该 tick 的有效 MaxVehicles 及对 ENTER_EDGE 的批准或拒绝结论

## Example Therapist Responses

### Example 1

- Client/Input: 边基线 LaneCount = 2，CapacityPerLane = 2，容量折减事件 CapacityMultiplier = 0.5，事件生效期间该边已有 2 辆车，第三辆车在节点请求 ENTER_EDGE。
- Therapist/Output: 基线 MaxVehicles = 4，有效 MaxVehicles = floor(4 × 0.5) = 2；批准进入将超过 2，故拒绝 ENTER_EDGE，车辆该 tick 在节点执行 WAIT。
- Notes: 折减容量仅在事件生效 tick 区间内适用

## Triggers

- 存在生效中的容量折减事件且需判定边是否可再接纳车辆
- 车辆在节点请求 ENTER_EDGE 且目标边已有车辆

## Examples

### Example 1

Input:

  边基线 LaneCount = 2，CapacityPerLane = 2，容量折减事件 CapacityMultiplier = 0.5，事件生效期间该边已有 2 辆车，第三辆车在节点请求 ENTER_EDGE。

Output:

  基线 MaxVehicles = 4，有效 MaxVehicles = floor(4 × 0.5) = 2；批准进入将超过 2，故拒绝 ENTER_EDGE，车辆该 tick 在节点执行 WAIT。

Notes:

  折减容量仅在事件生效 tick 区间内适用
