---
id: "5039d8df-eb63-5d2f-993f-bee9fd724a36"
name: "边车辆容量计算与冲突判定"
description: "按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算每条边的总车辆容量，并据此判定车辆进入或占用边时是否发生容量冲突。用于处理边容量、队列与冲突场景。"
version: "0.1.0"
tags:
  - "AFN"
  - "边容量"
  - "冲突判定"
  - "队列"
triggers:
  - "需要判断车辆能否进入某条边"
  - "需要处理边容量、队列或冲突"
  - "需要计算某条边的 MaxVehicles"
---

# 边车辆容量计算与冲突判定

按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算每条边的总车辆容量，并据此判定车辆进入或占用边时是否发生容量冲突。用于处理边容量、队列与冲突场景。

## Prompt

对目标边读取 LaneCount(edge) 与 CapacityPerLane(edge)，按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算总车辆容量。将当前占用车辆数与 MaxVehicles 比较：未达上限则允许进入/占用，达到或超过上限则判定为容量冲突并交由队列处理。仅输出容量值与冲突判定，不扩展到信号相位或车辆动作合法性校验。

## Objective

正确计算边容量并据此判定车辆进入/占用是否超限
## Applicable Signals

- 车辆请求进入某条边
- 边占用数接近或达到上限
- 需要评估队列是否因容量产生

## Contraindications

- 边无车道或容量参数缺失
- 仅涉及信号灯相位判定

## Intervention Moves

- 读取 LaneCount 与 CapacityPerLane
- 按公式计算 MaxVehicles
- 将当前占用数与 MaxVehicles 比较
- 输出是否容量冲突的判定

## Workflow Steps

- 获取目标边的 LaneCount(edge) 与 CapacityPerLane(edge)。
- 计算 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge)。
- 统计该边当前占用车辆数。
- 比较占用数与 MaxVehicles：未超限则允许进入/占用；达到或超过则判定容量冲突并进入队列处理。

## Constraints

- 容量必须严格按 LaneCount × CapacityPerLane 计算
- 仅在边具备车道与容量参数时执行

## Cautions

- 容量参数缺失时不得臆造容量值
- 本技能不判定信号相位，也不校验车辆动作合法性

## Output Contract

- 给出每条目标边的 MaxVehicles 值及是否发生容量冲突的判定结果。

## Triggers

- 需要判断车辆能否进入某条边
- 需要处理边容量、队列或冲突
- 需要计算某条边的 MaxVehicles
