---
id: "7548059d-836a-5d4c-9110-b1f22f319efc"
name: "边车辆容量计算"
description: "按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算每条边的总车辆容量，用于队列与冲突判定前的容量上限确认。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "容量计算"
  - "边容量"
  - "队列判定"
triggers:
  - "需要判断边是否达到容量上限"
  - "处理队列或冲突前需确定容量"
---

# 边车辆容量计算

按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算每条边的总车辆容量，用于队列与冲突判定前的容量上限确认。

## Prompt

对目标边读取 LaneCount(edge) 与 CapacityPerLane(edge) 两个属性，按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算总车辆容量，并输出每条边的 MaxVehicles 数值。仅执行容量计算，不涉及动作合法性或信号配时判断。

## Objective

正确计算边容量以支撑队列与冲突处理
## Applicable Signals

- 需要判断边是否达到容量上限
- 处理队列或冲突前需确定容量

## Contraindications

- 边无车道属性定义
- 仅涉及信号配时计算

## Intervention Moves

- 读取边的 LaneCount 与 CapacityPerLane 属性
- 按公式 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算
- 输出每条边的 MaxVehicles 数值

## Workflow Steps

- 确认目标边具备 LaneCount 与 CapacityPerLane 属性
- 按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算总车辆容量
- 输出每条边的 MaxVehicles 数值供队列与冲突判定使用

## Constraints

- 仅使用 LaneCount 与 CapacityPerLane 两个属性计算
- 不扩展到动作合法性或信号配时判断

## Cautions

- 若边缺少车道属性定义，不应强行计算容量

## Output Contract

- 输出每条边的 MaxVehicles 数值

## Triggers

- 需要判断边是否达到容量上限
- 处理队列或冲突前需确定容量
