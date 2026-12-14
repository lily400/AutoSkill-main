---
id: "7574723c-22e3-5e61-a085-9c53538f6fae"
name: "容量削减事件应用规则"
description: "在仿真推进到容量削减事件的生效窗口内时，对受影响边应用容量乘数，并在事件结束后恢复原容量。用于处理 REDUCE_CAPACITY 类型事件（如车道封闭）的时序约束。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "事件处理"
  - "容量乘数"
  - "时序约束"
triggers:
  - "存在 REDUCE_CAPACITY 类型事件"
  - "当前 tick 落在事件 StartTick 与 EndTick 之间"
examples:
  - input: "事件 I1：影响边 E9，类型 REDUCE_CAPACITY，CapacityMultiplier = 0.5，StartTick = 4，EndTick = 16；当前 tick = 10"
    output: "对边 E9 应用容量乘数 0.5，边 E9 容量减半"
    notes: "当前 tick 在窗口内，应用容量削减"
  - input: "事件 I1：影响边 E9，类型 REDUCE_CAPACITY，CapacityMultiplier = 0.5，StartTick = 4，EndTick = 16；当前 tick = 20"
    output: "不应用容量乘数，边 E9 保持原容量"
    notes: "当前 tick 晚于 EndTick，事件已结束"
---

# 容量削减事件应用规则

在仿真推进到容量削减事件的生效窗口内时，对受影响边应用容量乘数，并在事件结束后恢复原容量。用于处理 REDUCE_CAPACITY 类型事件（如车道封闭）的时序约束。

## Prompt

当仿真推进到某个 tick 时，检查是否存在 REDUCE_CAPACITY 类型事件且当前 tick 落在其 StartTick 与 EndTick 之间。若满足条件，对事件指定的受影响边应用 CapacityMultiplier 调整容量；若当前 tick 早于 StartTick 或晚于 EndTick，或事件类型不是容量削减，则不应用该规则。事件结束后应恢复受影响边的原容量。

## Objective

按事件定义在起止 tick 之间正确削减受影响边的容量
## Applicable Signals

- 存在 REDUCE_CAPACITY 类型事件
- 当前 tick 落在事件 StartTick 与 EndTick 之间

## Contraindications

- 当前 tick 早于 StartTick 或晚于 EndTick
- 事件类型不是容量削减

## Intervention Moves

- 识别 REDUCE_CAPACITY 事件及其受影响边
- 在 StartTick 至 EndTick 窗口内对受影响边应用 CapacityMultiplier
- 事件结束后恢复受影响边原容量

## Workflow Steps

- 检查当前 tick 是否存在 REDUCE_CAPACITY 类型事件
- 确认当前 tick 是否落在事件 StartTick 与 EndTick 之间
- 若在窗口内，对事件指定的受影响边应用 CapacityMultiplier 调整容量
- 事件结束后恢复受影响边的原容量

## Constraints

- 仅在 StartTick 与 EndTick 之间应用容量乘数
- 仅对事件指定的受影响边应用
- 事件结束后必须恢复原容量

## Cautions

- 不要在事件窗口外应用容量乘数
- 不要将容量削减规则应用于非 REDUCE_CAPACITY 类型事件

## Output Contract

- 受影响边容量按 CapacityMultiplier 调整，事件结束后恢复原容量

## Example Therapist Responses

### Example 1

- Client/Input: 事件 I1：影响边 E9，类型 REDUCE_CAPACITY，CapacityMultiplier = 0.5，StartTick = 4，EndTick = 16；当前 tick = 10
- Therapist/Output: 对边 E9 应用容量乘数 0.5，边 E9 容量减半
- Notes: 当前 tick 在窗口内，应用容量削减

### Example 2

- Client/Input: 事件 I1：影响边 E9，类型 REDUCE_CAPACITY，CapacityMultiplier = 0.5，StartTick = 4，EndTick = 16；当前 tick = 20
- Therapist/Output: 不应用容量乘数，边 E9 保持原容量
- Notes: 当前 tick 晚于 EndTick，事件已结束

## Triggers

- 存在 REDUCE_CAPACITY 类型事件
- 当前 tick 落在事件 StartTick 与 EndTick 之间

## Examples

### Example 1

Input:

  事件 I1：影响边 E9，类型 REDUCE_CAPACITY，CapacityMultiplier = 0.5，StartTick = 4，EndTick = 16；当前 tick = 10

Output:

  对边 E9 应用容量乘数 0.5，边 E9 容量减半

Notes:

  当前 tick 在窗口内，应用容量削减

### Example 2

Input:

  事件 I1：影响边 E9，类型 REDUCE_CAPACITY，CapacityMultiplier = 0.5，StartTick = 4，EndTick = 16；当前 tick = 20

Output:

  不应用容量乘数，边 E9 保持原容量

Notes:

  当前 tick 晚于 EndTick，事件已结束
