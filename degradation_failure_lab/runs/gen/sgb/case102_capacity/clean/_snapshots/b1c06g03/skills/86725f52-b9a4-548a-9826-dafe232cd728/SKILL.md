---
id: "86725f52-b9a4-548a-9826-dafe232cd728"
name: "事件生效与恢复判定"
description: "在 Incident Resolution Phase 中，按 StartTick/EndTick 半开区间判定事件在某个 tick 是否生效；事件结束后将受影响边恢复为基线属性，除非该边仍被其他活动事件修改。适用于需要逐 tick 判定事件状态或处理事件到期恢复的场景。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "事件处理"
  - "时间区间判定"
  - "Incident Resolution Phase"
triggers:
  - "需要判断某 tick 上事件是否生效"
  - "事件 EndTick 已过需恢复边属性"
  - "Incident Resolution Phase 逐 tick 处理事件"
examples:
  - input: "事件 StartTick=3, EndTick=5, 当前 tick t=4"
    output: "事件生效，应用其效果"
    notes: "3 <= 4 < 5 成立"
  - input: "事件 StartTick=3, EndTick=5, 当前 tick t=5"
    output: "事件不生效，边恢复基线属性（若无其他活动事件）"
    notes: "EndTick 排他"
---

# 事件生效与恢复判定

在 Incident Resolution Phase 中，按 StartTick/EndTick 半开区间判定事件在某个 tick 是否生效；事件结束后将受影响边恢复为基线属性，除非该边仍被其他活动事件修改。适用于需要逐 tick 判定事件状态或处理事件到期恢复的场景。

## Prompt

在 Incident Resolution Phase 处理每个 tick 时：1) 对每个事件检查 StartTick <= t < EndTick，成立则应用其效果；2) 若 t >= EndTick，将该边恢复为基线属性；3) 若该边同时被其他活动事件修改，则不得单独恢复基线，需按活动事件合并后的结果确定边状态；4) 输出该 tick 的边状态与生效事件列表。

## Objective

正确判定每个 tick 的事件生效状态并恢复边基线属性
## Applicable Signals

- 需要判断某 tick 上事件是否生效
- 事件 EndTick 已过需恢复边属性

## Contraindications

- 事件尚未开始
- 存在多个重叠事件需合并时不可单独恢复基线

## Intervention Moves

- 对每个事件检查 StartTick <= t < EndTick
- 成立则应用事件效果
- t >= EndTick 时将边恢复为基线属性
- 若边仍被其他活动事件修改则不单独恢复基线

## Workflow Steps

- 读取事件的 StartTick、EndTick、AffectedEdgeID 与 EffectType
- 判定 StartTick <= t < EndTick 是否成立
- 成立则应用事件效果（CLOSE_EDGE 或 REDUCE_CAPACITY）
- 若 t >= EndTick，检查该边是否被其他活动事件修改
- 无其他活动事件时恢复边基线属性，否则按活动事件合并结果确定边状态
- 输出该 tick 的边状态与生效事件列表

## Constraints

- EndTick 为排他边界，t 等于 EndTick 时事件不再生效
- 恢复基线仅在无其他活动事件修改该边时执行

## Cautions

- 多个重叠事件作用于同一边时，不可单独恢复基线，需合并活动事件效果

## Output Contract

- 每个 tick 的边状态与生效事件列表

## Example Therapist Responses

### Example 1

- Client/Input: 事件 StartTick=3, EndTick=5, 当前 tick t=4
- Therapist/Output: 事件生效，应用其效果
- Notes: 3 <= 4 < 5 成立

### Example 2

- Client/Input: 事件 StartTick=3, EndTick=5, 当前 tick t=5
- Therapist/Output: 事件不生效，边恢复基线属性（若无其他活动事件）
- Notes: EndTick 排他

## Triggers

- 需要判断某 tick 上事件是否生效
- 事件 EndTick 已过需恢复边属性
- Incident Resolution Phase 逐 tick 处理事件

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

  事件不生效，边恢复基线属性（若无其他活动事件）

Notes:

  EndTick 排他
