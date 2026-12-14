---
id: "f89fb407-45f6-548b-a1c9-f6222532f745"
name: "事件按tick生效判定与边属性恢复规则"
description: "在仿真每个tick的事件解析阶段，依据事件的StartTick/EndTick（EndTick排他）区间判定事件是否生效，并在事件结束后将受影响边恢复为基线属性（除非被其他活跃事件修改）。用于实现或校验事件生命周期逻辑。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "事件生命周期"
  - "tick解析"
  - "边属性恢复"
triggers:
  - "需要判断某事件在tick t是否生效"
  - "需要处理事件结束后的边属性恢复"
  - "实现或校验事件生命周期逻辑"
examples:
  - input: "事件 StartTick=3, EndTick=5, 当前 tick t=4"
    output: "事件生效，应用其效果"
    notes: "3 <= 4 < 5 成立"
  - input: "事件 StartTick=3, EndTick=5, 当前 tick t=5"
    output: "事件失效，边恢复为基线属性（除非被其他活跃事件修改）"
    notes: "EndTick为排他边界"
---

# 事件按tick生效判定与边属性恢复规则

在仿真每个tick的事件解析阶段，依据事件的StartTick/EndTick（EndTick排他）区间判定事件是否生效，并在事件结束后将受影响边恢复为基线属性（除非被其他活跃事件修改）。用于实现或校验事件生命周期逻辑。

## Prompt

在事件解析阶段处理每个活跃事件：对每个事件，判断当前tick t是否满足 StartTick <= t < EndTick。若满足，则应用该事件效果（CLOSE_EDGE 或 REDUCE_CAPACITY 及其 CapacityMultiplier）；若 t >= EndTick，则将该边恢复为基线属性，除非该边仍被另一个活跃事件修改。输出每个tick的事件生效/失效判定结果及恢复后的边属性。

## Objective

正确判定事件在给定tick是否生效并处理恢复逻辑
## Applicable Signals

- 事件定义包含StartTick、EndTick、EffectType
- 需要按tick推进仿真并解析事件效果
- 需要判断边是否应恢复基线属性

## Contraindications

- 事件定义缺少StartTick/EndTick
- 需要处理非事件类状态变更

## Intervention Moves

- 读取事件的StartTick与EndTick（EndTick为排他）
- 判断 StartTick <= t < EndTick 是否成立
- 成立则应用事件效果，否则不应用
- 当 t >= EndTick 时将边恢复为基线属性，除非被其他活跃事件修改

## Workflow Steps

- 在tick t的事件解析阶段遍历事件
- 对每个事件判断 StartTick <= t < EndTick
- 若在区间内，应用事件效果（CLOSE_EDGE 或 REDUCE_CAPACITY 及 CapacityMultiplier）
- 若 t >= EndTick，将边恢复为基线属性，除非该边仍被其他活跃事件修改
- 记录每个tick的事件生效/失效判定结果及恢复后的边属性

## Constraints

- EndTick为排他边界，t等于EndTick时事件不再生效
- 恢复基线属性前需检查是否存在其他活跃事件修改该边

## Cautions

- 多个事件可能同时影响同一条边，恢复逻辑需考虑叠加情况

## Output Contract

- 每个tick的事件生效/失效判定结果及恢复后的边属性

## Example Therapist Responses

### Example 1

- Client/Input: 事件 StartTick=3, EndTick=5, 当前 tick t=4
- Therapist/Output: 事件生效，应用其效果
- Notes: 3 <= 4 < 5 成立

### Example 2

- Client/Input: 事件 StartTick=3, EndTick=5, 当前 tick t=5
- Therapist/Output: 事件失效，边恢复为基线属性（除非被其他活跃事件修改）
- Notes: EndTick为排他边界

## Triggers

- 需要判断某事件在tick t是否生效
- 需要处理事件结束后的边属性恢复
- 实现或校验事件生命周期逻辑

## Examples

### Example 1

Input:

  事件 StartTick=3, EndTick=5, 当前 tick t=4

Output:

  事件生效，应用其效果

Notes:

  3 <= 4 < 5 成立

### Example 2

Input:

  事件 StartTick=3, EndTick=5, 当前 tick t=5

Output:

  事件失效，边恢复为基线属性（除非被其他活跃事件修改）

Notes:

  EndTick为排他边界
