---
id: "e2d6157c-4efe-5902-a410-3c672bd6334e"
name: "容量折减事故处理"
description: "当某条边存在活动事故并给出容量乘数时，按乘数折减该边的有效容量，并据此更新该边的通行与排队状态。适用于含容量折减事故的逐tick仿真推进。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "事故处理"
  - "容量折减"
  - "逐tick推进"
triggers:
  - "某边存在活动事故且给出容量乘数"
  - "需要更新受影响边的排队与通行状态"
examples:
  - input: "边E9（N4到N9）存在活动事故I1，CapacityMultiplier = 0.5"
    output: "E9有效容量按0.5折减，并据此更新E9的通行与排队状态"
    notes: "仅处理容量折减，不涉及信号相位"
---

# 容量折减事故处理

当某条边存在活动事故并给出容量乘数时，按乘数折减该边的有效容量，并据此更新该边的通行与排队状态。适用于含容量折减事故的逐tick仿真推进。

## Prompt

识别当前tick中带有容量乘数的活动事故，定位其受影响边，按乘数折减该边有效容量，并据此更新该边的通行与排队状态。仅处理容量折减这一微操作，不进行信号相位判定或全局路径重规划。

## Objective

依据事故容量乘数计算受影响边的有效容量并更新通行状态
## Applicable Signals

- 活动事故记录中包含CapacityMultiplier字段
- 事故关联到具体边（如起点到终点的边）
- 需要反映事故对边通行能力的影响

## Contraindications

- 无事故或容量乘数为1的正常边
- 需要全局路径重规划的场景

## Intervention Moves

- 读取事故的容量乘数
- 定位事故影响的边
- 以乘数折减该边有效容量
- 依据折减后容量更新该边通行与排队状态

## Workflow Steps

- 在当前tick的活动事故中筛选带容量乘数的事故
- 确定该事故影响的边
- 用容量乘数折减该边有效容量
- 依据折减后的有效容量更新该边的通行与排队状态

## Constraints

- 仅处理容量折减，不改变信号相位判定
- 不进行全局路径重规划

## Cautions

- 容量乘数可能小于1，折减后容量不得为负
- 需确认事故在该tick仍处于活动状态

## Output Contract

- 输出受影响边的折减后有效容量及更新后的通行/排队状态

## Example Therapist Responses

### Example 1

- Client/Input: 边E9（N4到N9）存在活动事故I1，CapacityMultiplier = 0.5
- Therapist/Output: E9有效容量按0.5折减，并据此更新E9的通行与排队状态
- Notes: 仅处理容量折减，不涉及信号相位

## Triggers

- 某边存在活动事故且给出容量乘数
- 需要更新受影响边的排队与通行状态

## Examples

### Example 1

Input:

  边E9（N4到N9）存在活动事故I1，CapacityMultiplier = 0.5

Output:

  E9有效容量按0.5折减，并据此更新E9的通行与排队状态

Notes:

  仅处理容量折减，不涉及信号相位
