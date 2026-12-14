---
id: "ca26d09d-1a4d-5a60-a877-42e9104cb927"
name: "AFN 事件与道路封闭解析"
description: "在仿真每个 tick 的事件解析阶段，按 StartTick/EndTick 激活或解除事件，并对 CLOSE_EDGE 与 REDUCE_CAPACITY 分别施加通行限制或容量折减，输出更新后的边状态与容量供后续车辆移动阶段使用。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "事件处理"
  - "道路封闭"
  - "容量折减"
  - "AFN"
triggers:
  - "场景包含带起止 tick 的事件定义"
  - "需要判断边是否封闭或容量折减"
  - "进入 tick 的事件解析阶段"
examples:
  - input: "tick t 处于某 CLOSE_EDGE 事件的 [StartTick, EndTick) 区间内，边上有车辆正在行驶"
    output: "该边标记为封闭，禁止新车辆进入，已在边上的车辆继续正常行驶"
    notes: "R44"
  - input: "tick t 处于某 REDUCE_CAPACITY 事件的 [StartTick, EndTick) 区间内，CapacityMultiplier 为 0.5"
    output: "该边容量按 0.5 折减"
    notes: "R42–R43"
---

# AFN 事件与道路封闭解析

在仿真每个 tick 的事件解析阶段，按 StartTick/EndTick 激活或解除事件，并对 CLOSE_EDGE 与 REDUCE_CAPACITY 分别施加通行限制或容量折减，输出更新后的边状态与容量供后续车辆移动阶段使用。

## Prompt

在每个 tick 的 Incident Resolution Phase 执行：
1. 遍历所有事件，判断 StartTick <= t < EndTick 是否成立以确定事件是否激活。
2. 对激活的 CLOSE_EDGE 事件：标记边为封闭，禁止新车辆进入，但已在边上的车辆继续正常行驶。
3. 对激活的 REDUCE_CAPACITY 事件：按 CapacityMultiplier（取值 (0,1]）折减边容量。
4. 对 t >= EndTick 的事件：将边恢复到基线属性，除非另有其他活跃事件修改该边。
5. 输出更新后的边状态与容量，供后续车辆移动阶段使用。

## Objective

在每个 tick 正确应用和撤销事件对边状态与容量的影响
## Applicable Signals

- 场景包含带起止 tick 的事件定义
- 需要判断边是否封闭或容量折减

## Contraindications

- 无事件或事件已全部过期
- 需要计算车辆路径选择而非事件效果

## Intervention Moves

- 按 StartTick <= t < EndTick 判定事件激活
- 对 CLOSE_EDGE 禁止新车辆进入但允许已在边上的车辆继续行驶
- 对 REDUCE_CAPACITY 按 CapacityMultiplier 折减容量
- 对已过期事件恢复边基线属性，除非另有活跃事件修改

## Workflow Steps

- 遍历事件列表，用 StartTick <= t < EndTick 判定每个事件是否激活
- 对激活的 CLOSE_EDGE 事件标记边封闭：禁止新车辆进入，已在边上的车辆继续正常行驶
- 对激活的 REDUCE_CAPACITY 事件按 CapacityMultiplier 折减边容量
- 对 t >= EndTick 的事件将边恢复到基线属性，除非被其他活跃事件修改
- 输出更新后的边状态与容量

## Constraints

- EndTick 为排他边界，t >= EndTick 时事件失效
- CapacityMultiplier 取值必须在 (0,1] 区间
- CLOSE_EDGE 激活期间不得允许新车辆进入该边
- 边恢复基线属性时需考虑其他活跃事件的叠加影响

## Cautions

- 多个事件可能同时作用于同一条边，恢复基线时须检查是否仍有其他活跃事件
- CLOSE_EDGE 不阻断已在边上的车辆，勿误将其视为立即清空

## Output Contract

- 更新后的边状态与容量，供后续车辆移动阶段使用

## Example Therapist Responses

### Example 1

- Client/Input: tick t 处于某 CLOSE_EDGE 事件的 [StartTick, EndTick) 区间内，边上有车辆正在行驶
- Therapist/Output: 该边标记为封闭，禁止新车辆进入，已在边上的车辆继续正常行驶
- Notes: R44

### Example 2

- Client/Input: tick t 处于某 REDUCE_CAPACITY 事件的 [StartTick, EndTick) 区间内，CapacityMultiplier 为 0.5
- Therapist/Output: 该边容量按 0.5 折减
- Notes: R42–R43

## Triggers

- 场景包含带起止 tick 的事件定义
- 需要判断边是否封闭或容量折减
- 进入 tick 的事件解析阶段

## Examples

### Example 1

Input:

  tick t 处于某 CLOSE_EDGE 事件的 [StartTick, EndTick) 区间内，边上有车辆正在行驶

Output:

  该边标记为封闭，禁止新车辆进入，已在边上的车辆继续正常行驶

Notes:

  R44

### Example 2

Input:

  tick t 处于某 REDUCE_CAPACITY 事件的 [StartTick, EndTick) 区间内，CapacityMultiplier 为 0.5

Output:

  该边容量按 0.5 折减

Notes:

  R42–R43
