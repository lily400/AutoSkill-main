---
id: "906faee9-654a-56de-95b1-076f026835f7"
name: "边最大容量计算"
description: "按 LaneCount(edge) × CapacityPerLane(edge) 计算边的 MaxVehicles，作为容量准入判定的输入阈值。当需要确定某条边的占用上限时使用。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "容量规则"
  - "参数化容量公式"
  - "MaxVehicles"
triggers:
  - "需要确定某条边的占用上限"
  - "需要为容量准入判定提供 MaxVehicles 阈值"
---

# 边最大容量计算

按 LaneCount(edge) × CapacityPerLane(edge) 计算边的 MaxVehicles，作为容量准入判定的输入阈值。当需要确定某条边的占用上限时使用。

## Prompt

给定一条边的 LaneCount 与 CapacityPerLane，按公式 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算该边的最大车辆容量，并输出数值结果。仅做容量口径计算，不执行准入判定或回退逻辑。

## Objective

提供边最大车辆容量的标准计算口径
## Applicable Signals

- 需要确定某条边的占用上限
- 已获得该边的车道数与每车道容量参数

## Contraindications

- 车道参数缺失或边未定义

## Intervention Moves

- 读取该边的 LaneCount 与 CapacityPerLane
- 按公式相乘得到 MaxVehicles
- 输出该边的 MaxVehicles 数值

## Workflow Steps

- 确认目标边已定义且具备 LaneCount 与 CapacityPerLane 参数
- 计算 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge)
- 返回该边的 MaxVehicles 数值作为容量阈值

## Constraints

- 仅计算容量口径，不包含准入判定或回退逻辑
- 车道参数缺失或边未定义时不得计算

## Cautions

- 计算结果仅作为容量准入判定的输入，不直接决定车辆是否可进入

## Output Contract

- 得到该边的 MaxVehicles 数值

## Triggers

- 需要确定某条边的占用上限
- 需要为容量准入判定提供 MaxVehicles 阈值
