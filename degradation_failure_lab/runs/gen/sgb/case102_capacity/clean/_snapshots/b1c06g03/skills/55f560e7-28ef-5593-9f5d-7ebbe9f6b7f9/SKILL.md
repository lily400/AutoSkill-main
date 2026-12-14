---
id: "55f560e7-28ef-5593-9f5d-7ebbe9f6b7f9"
name: "货物装载容量校验"
description: "在将货物装载到车辆前，校验货物 SizeUnits 与车辆当前载重之和是否不超过车辆 CapacityUnits；若超载则拒绝装载。用于任何装载决策或控制器动作执行前的容量合规检查。"
version: "0.1.0"
tags:
  - "物流仿真"
  - "装载校验"
  - "容量约束"
  - "合规检查"
triggers:
  - "控制器或场景决定将某货物装载到某车辆"
  - "需要判断装载动作是否合法"
---

# 货物装载容量校验

在将货物装载到车辆前，校验货物 SizeUnits 与车辆当前载重之和是否不超过车辆 CapacityUnits；若超载则拒绝装载。用于任何装载决策或控制器动作执行前的容量合规检查。

## Prompt

在执行装载动作前，确认货物已到达起点节点且目标车辆非 OFFLINE。读取该货物的 SizeUnits 与目标车辆的当前载重，计算二者之和并与车辆 CapacityUnits 比较。若和不超过 CapacityUnits，则给出装载许可；否则拒绝装载。在结论中附上容量校验结果（SizeUnits、当前载重、CapacityUnits 及比较结果）。仅做容量合规判定，不改变货物状态或车辆移动逻辑。

## Objective

防止超载装载，确保装载动作满足容量约束
## Applicable Signals

- 存在待装载货物与目标车辆
- 货物已到达起点节点且车辆非 OFFLINE
- 需要确认装载动作是否满足容量约束

## Contraindications

- 货物尚未到达起点节点
- 车辆处于 OFFLINE 状态

## Intervention Moves

- 读取货物 SizeUnits
- 读取车辆当前载重与 CapacityUnits
- 计算 SizeUnits 与当前载重之和
- 比较和与 CapacityUnits 并给出许可或拒绝结论

## Workflow Steps

- 确认货物已到达起点节点且车辆非 OFFLINE。
- 读取货物 SizeUnits 与车辆当前载重。
- 计算 SizeUnits 加当前载重之和。
- 若和不超过 CapacityUnits，输出装载许可；否则输出拒绝装载。
- 在结论中附上容量校验结果。

## Constraints

- 仅当 SizeUnits 加车辆当前载重不超过 CapacityUnits 时才允许装载。
- 本规则只做容量合规判定，不处理货物状态流转或车辆移动逻辑。

## Cautions

- 车辆处于 OFFLINE 时不适用本校验，需先由场景或控制器显式激活。
- 货物未到达起点节点时不应执行装载校验。

## Output Contract

- 装载许可或拒绝结论，附容量校验结果（SizeUnits、当前载重、CapacityUnits 及比较结果）。

## Triggers

- 控制器或场景决定将某货物装载到某车辆
- 需要判断装载动作是否合法
