---
id: "feff6b7e-f2ea-5dac-ac97-9f5672e19e97"
name: "容量折减事件应用"
description: "当某条边存在带 CapacityMultiplier 的活动事件（如事故或封路）时，将该乘子应用到该边的有效容量，得到折减后的有效容量，供后续排队与冲突计算使用。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "容量调整"
  - "事件处理"
  - "乘子折减"
triggers:
  - "某边存在活动事件且带 CapacityMultiplier"
  - "需要更新受影响边的有效容量"
examples:
  - input: "边 E9（N4 到 N9）存在活动事件 I1，CapacityMultiplier = 0.5"
    output: "E9 的有效容量按 0.5 折减后的值，供排队与冲突计算使用"
    notes: "仅应用容量乘子，不涉及信号相位"
---

# 容量折减事件应用

当某条边存在带 CapacityMultiplier 的活动事件（如事故或封路）时，将该乘子应用到该边的有效容量，得到折减后的有效容量，供后续排队与冲突计算使用。

## Prompt

识别受影响边上的活动事件及其 CapacityMultiplier，用该乘子折减该边的有效容量，输出折减后的有效容量供排队与冲突计算使用。仅处理容量折减，不处理信号相位判定。

## Objective

将事件容量乘子应用到受影响边的有效容量
## Applicable Signals

- 某边存在活动事件且带 CapacityMultiplier
- 需要更新受影响边的有效容量

## Contraindications

- 无活动事件
- 需要处理信号相位而非容量

## Intervention Moves

- 定位受影响边上的活动事件
- 读取事件的 CapacityMultiplier
- 以乘子折减该边有效容量
- 输出折减后有效容量供排队计算

## Workflow Steps

- 确认目标边上存在活动事件且该事件带有 CapacityMultiplier
- 读取该事件的 CapacityMultiplier 值
- 将该乘子应用到该边的有效容量，计算折减后有效容量
- 输出折减后有效容量，供后续排队与冲突计算使用

## Constraints

- 仅对存在活动事件且带 CapacityMultiplier 的边执行折减
- 折减结果仅用于容量相关计算，不用于信号相位判定

## Cautions

- 无活动事件时不应改变有效容量
- 信号相位通行判定属于其他技能，不应在此处理

## Output Contract

- 输出受影响边的折减后有效容量供排队计算使用

## Example Therapist Responses

### Example 1

- Client/Input: 边 E9（N4 到 N9）存在活动事件 I1，CapacityMultiplier = 0.5
- Therapist/Output: E9 的有效容量按 0.5 折减后的值，供排队与冲突计算使用
- Notes: 仅应用容量乘子，不涉及信号相位

## Triggers

- 某边存在活动事件且带 CapacityMultiplier
- 需要更新受影响边的有效容量

## Examples

### Example 1

Input:

  边 E9（N4 到 N9）存在活动事件 I1，CapacityMultiplier = 0.5

Output:

  E9 的有效容量按 0.5 折减后的值，供排队与冲突计算使用

Notes:

  仅应用容量乘子，不涉及信号相位
