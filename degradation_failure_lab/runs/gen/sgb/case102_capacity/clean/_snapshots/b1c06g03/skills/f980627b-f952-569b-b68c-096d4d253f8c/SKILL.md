---
id: "f980627b-f952-569b-b68c-096d4d253f8c"
name: "事件容量折减计算"
description: "在道路事件生效期间，按 CapacityMultiplier 对边的基线最大车辆数进行折减，得到有效容量。用于事件激活区间内更新受影响边的有效 MaxVehicles。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "容量计算"
  - "事件折减"
  - "AFN"
triggers:
  - "存在激活事件且带 CapacityMultiplier"
  - "需要更新受影响边的有效容量"
examples:
  - input: "边 E9 基线 LaneCount = 2，CapacityPerLane = 2，事件 I1 在 ticks 4-15 生效，CapacityMultiplier = 0.5"
    output: "基线 MaxVehicles = 4；事件期间有效 MaxVehicles = floor(4 × 0.5) = 2"
    notes: "仅在 ticks 4-15 内应用折减"
---

# 事件容量折减计算

在道路事件生效期间，按 CapacityMultiplier 对边的基线最大车辆数进行折减，得到有效容量。用于事件激活区间内更新受影响边的有效 MaxVehicles。

## Prompt

当存在激活事件且该事件带有 CapacityMultiplier 时，先取受影响边的基线最大车辆数（LaneCount × CapacityPerLane），再乘以事件的 CapacityMultiplier，向下取整得到有效 MaxVehicles。仅在事件激活区间内应用折减；区间外恢复基线容量。

## Objective

计算事件期间边的有效最大车辆数
## Applicable Signals

- 事件处于激活区间（含起止 tick）
- 事件定义了 CapacityMultiplier
- 目标边有基线 LaneCount 与 CapacityPerLane

## Contraindications

- 无激活事件
- 需要处理信号或装卸逻辑

## Intervention Moves

- 读取边的基线 LaneCount 与 CapacityPerLane
- 计算基线 MaxVehicles = LaneCount × CapacityPerLane
- 乘以 CapacityMultiplier 并向下取整得到有效 MaxVehicles

## Workflow Steps

- 确认事件处于激活区间且带 CapacityMultiplier
- 取受影响边的基线 LaneCount 与 CapacityPerLane
- 计算基线 MaxVehicles = LaneCount × CapacityPerLane
- 有效 MaxVehicles = floor(基线 MaxVehicles × CapacityMultiplier)
- 在事件激活区间内以有效 MaxVehicles 作为该边容量

## Constraints

- 折减仅在事件激活区间内生效
- 结果需向下取整
- 区间外应使用基线容量

## Cautions

- 多个事件叠加时的组合规则若未定义，应视为未定义行为并显式标注

## Output Contract

- 输出折减后的有效 MaxVehicles 值（整数），并说明所用基线容量与 CapacityMultiplier。

## Example Therapist Responses

### Example 1

- Client/Input: 边 E9 基线 LaneCount = 2，CapacityPerLane = 2，事件 I1 在 ticks 4-15 生效，CapacityMultiplier = 0.5
- Therapist/Output: 基线 MaxVehicles = 4；事件期间有效 MaxVehicles = floor(4 × 0.5) = 2
- Notes: 仅在 ticks 4-15 内应用折减

## Triggers

- 存在激活事件且带 CapacityMultiplier
- 需要更新受影响边的有效容量

## Examples

### Example 1

Input:

  边 E9 基线 LaneCount = 2，CapacityPerLane = 2，事件 I1 在 ticks 4-15 生效，CapacityMultiplier = 0.5

Output:

  基线 MaxVehicles = 4；事件期间有效 MaxVehicles = floor(4 × 0.5) = 2

Notes:

  仅在 ticks 4-15 内应用折减
