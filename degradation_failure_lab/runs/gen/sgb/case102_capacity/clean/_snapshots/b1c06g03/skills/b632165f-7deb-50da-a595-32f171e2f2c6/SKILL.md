---
id: "b632165f-7deb-50da-a595-32f171e2f2c6"
name: "AFN 货物装载容量校验"
description: "在 AFN 仿真中，将 PENDING_AT_ORIGIN 货物装载到非 OFFLINE 车辆前，校验货物 SizeUnits 与车辆当前载重之和是否不超过车辆 CapacityUnits，并给出允许或拒绝装载的结论。"
version: "0.1.0"
tags:
  - "AFN"
  - "装载"
  - "容量校验"
  - "约束校验"
  - "交通仿真"
triggers:
  - "需要将 PENDING_AT_ORIGIN 货物分配到车辆"
  - "车辆已有部分载重并准备继续装载"
  - "装载动作执行前需要判断是否超载"
examples:
  - input: "货物 SizeUnits=3，车辆当前载重=4，CapacityUnits=10"
    output: "允许装载（3+4=7 ≤ 10）"
    notes: "满足容量约束"
  - input: "货物 SizeUnits=5，车辆当前载重=8，CapacityUnits=10"
    output: "拒绝装载，保持原状态（5+8=13 > 10）"
    notes: "超出容量约束"
---

# AFN 货物装载容量校验

在 AFN 仿真中，将 PENDING_AT_ORIGIN 货物装载到非 OFFLINE 车辆前，校验货物 SizeUnits 与车辆当前载重之和是否不超过车辆 CapacityUnits，并给出允许或拒绝装载的结论。

## Prompt

当需要把一件 PENDING_AT_ORIGIN 货物装载到一辆非 OFFLINE 车辆时，执行容量校验：读取货物 SizeUnits 与车辆当前载重，计算两者之和，与车辆 CapacityUnits 比较。若之和不超过 CapacityUnits，则允许装载；否则拒绝装载并保持货物与车辆原状态不变。仅做单一装载动作的容量判定，不处理货物状态流转、车辆移动或其他规则。

## Objective

确保装载动作满足车辆容量约束，避免超载。
## Applicable Signals

- 货物状态为 PENDING_AT_ORIGIN
- 车辆处于可操作（非 OFFLINE）状态
- 存在待装载货物与目标车辆

## Contraindications

- 货物状态不是 PENDING_AT_ORIGIN
- 车辆处于 OFFLINE 状态
- 需要处理货物状态流转或车辆移动等非容量校验任务

## Intervention Moves

- 读取货物 SizeUnits
- 读取车辆当前载重与 CapacityUnits
- 计算 SizeUnits 与当前载重之和
- 比较之和与 CapacityUnits 并给出允许或拒绝结论

## Workflow Steps

- 确认货物状态为 PENDING_AT_ORIGIN 且车辆非 OFFLINE。
- 读取货物 SizeUnits、车辆当前载重与 CapacityUnits。
- 计算 SizeUnits 与车辆当前载重之和。
- 若之和不超过 CapacityUnits，则判定允许装载；否则判定拒绝装载。
- 拒绝装载时保持货物与车辆原状态不变。

## Constraints

- 仅当 SizeUnits 加车辆当前载重不超过 CapacityUnits 时才允许装载。
- 校验仅针对单一装载动作，不扩展到其他规则。

## Cautions

- 车辆处于 OFFLINE 时不进行装载校验。
- 货物状态非 PENDING_AT_ORIGIN 时不适用本校验。

## Output Contract

- 装载决策结果：允许装载，或拒绝装载并保留原状态。

## Example Therapist Responses

### Example 1

- Client/Input: 货物 SizeUnits=3，车辆当前载重=4，CapacityUnits=10
- Therapist/Output: 允许装载（3+4=7 ≤ 10）
- Notes: 满足容量约束

### Example 2

- Client/Input: 货物 SizeUnits=5，车辆当前载重=8，CapacityUnits=10
- Therapist/Output: 拒绝装载，保持原状态（5+8=13 > 10）
- Notes: 超出容量约束

## Triggers

- 需要将 PENDING_AT_ORIGIN 货物分配到车辆
- 车辆已有部分载重并准备继续装载
- 装载动作执行前需要判断是否超载

## Examples

### Example 1

Input:

  货物 SizeUnits=3，车辆当前载重=4，CapacityUnits=10

Output:

  允许装载（3+4=7 ≤ 10）

Notes:

  满足容量约束

### Example 2

Input:

  货物 SizeUnits=5，车辆当前载重=8，CapacityUnits=10

Output:

  拒绝装载，保持原状态（5+8=13 > 10）

Notes:

  超出容量约束
