---
id: "501dc97f-2afa-52e9-84f5-3ef369aceac1"
name: "有效边容量计算规则"
description: "按 LaneCount × CapacityPerLane 得到基线最大车辆数，再乘以事件 CapacityMultiplier 并向下取整，得到事件期间该边的有效 MaxVehicles。适用于需要推导折减期间边容量的场景。"
version: "0.1.0"
tags:
  - "容量计算"
  - "有效容量"
  - "取整规则"
  - "AFN"
triggers:
  - "需要计算某条边在事件期间的有效容量"
  - "需要确认容量折减后的取整方式"
  - "已知 LaneCount、CapacityPerLane 与 CapacityMultiplier"
examples:
  - input: "E9 基线 LaneCount=2, CapacityPerLane=2, 事件 CapacityMultiplier=0.5"
    output: "基线 MaxVehicles=4，有效 MaxVehicles=floor(4×0.5)=2"
    notes: "仅计算容量，不裁决车辆准入"
---

# 有效边容量计算规则

按 LaneCount × CapacityPerLane 得到基线最大车辆数，再乘以事件 CapacityMultiplier 并向下取整，得到事件期间该边的有效 MaxVehicles。适用于需要推导折减期间边容量的场景。

## Prompt

当需要计算某条边在事件（如容量折减事件）期间的有效容量时：
1. 读取该边的 LaneCount 与 CapacityPerLane，计算基线 MaxVehicles = LaneCount × CapacityPerLane。
2. 读取事件生效期间的 CapacityMultiplier。
3. 计算有效 MaxVehicles = floor(基线 MaxVehicles × CapacityMultiplier)，向下取整。
4. 输出该边的有效 MaxVehicles 数值，并说明所用基线值与乘数。
仅做容量数值推导，不进行准入裁决或冲突判定。

## Objective

提供可复用的有效容量计算公式与取整规则。
## Applicable Signals

- 存在事件 CapacityMultiplier 且需推导边容量
- 需要确认向下取整方式

## Contraindications

- 无容量乘数信息
- 与容量无关的判定（如准入裁决、信号配时）

## Intervention Moves

- 计算基线 MaxVehicles = LaneCount × CapacityPerLane
- 乘以 CapacityMultiplier 后向下取整得到有效 MaxVehicles

## Workflow Steps

- 读取 LaneCount 与 CapacityPerLane，计算基线 MaxVehicles
- 读取事件 CapacityMultiplier
- 计算有效 MaxVehicles = floor(基线 MaxVehicles × CapacityMultiplier)
- 输出有效 MaxVehicles 数值及计算依据

## Constraints

- 结果必须向下取整
- 仅输出容量数值，不包含准入裁决

## Cautions

- 乘数仅在其生效期间适用
- 基线值需来自该边自身参数

## Output Contract

- 输出该边的有效 MaxVehicles 数值，并附基线值与乘数说明。

## Example Therapist Responses

### Example 1

- Client/Input: E9 基线 LaneCount=2, CapacityPerLane=2, 事件 CapacityMultiplier=0.5
- Therapist/Output: 基线 MaxVehicles=4，有效 MaxVehicles=floor(4×0.5)=2
- Notes: 仅计算容量，不裁决车辆准入

## Triggers

- 需要计算某条边在事件期间的有效容量
- 需要确认容量折减后的取整方式
- 已知 LaneCount、CapacityPerLane 与 CapacityMultiplier

## Examples

### Example 1

Input:

  E9 基线 LaneCount=2, CapacityPerLane=2, 事件 CapacityMultiplier=0.5

Output:

  基线 MaxVehicles=4，有效 MaxVehicles=floor(4×0.5)=2

Notes:

  仅计算容量，不裁决车辆准入
