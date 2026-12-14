---
id: "58fdb77c-928c-50b4-b258-b4b6e527b1be"
name: "AFN Tick 状态快照输出格式"
description: "按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 分区输出 AFN 仿真 tick 状态快照，包含 TimeTick、ScoreSoFar 及各实体状态字段；用于每个 tick 结束后的状态记录与校验。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "格式模板"
  - "tick"
triggers:
  - "需要输出或校验 tick 快照"
  - "tick 处理结束需要记录状态"
examples:
  - input: "tick 1 处理完成，V1 已装载 C1 并在 N1 空闲"
    output: "GLOBAL\nTimeTick: 1\nScoreSoFar: 0"
    notes: "示例仅展示 GLOBAL 分区片段"
---

# AFN Tick 状态快照输出格式

按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 分区输出 AFN 仿真 tick 状态快照，包含 TimeTick、ScoreSoFar 及各实体状态字段；用于每个 tick 结束后的状态记录与校验。

## Prompt

在 tick 处理完成后，按固定分区结构输出状态快照：先写 GLOBAL 分区（含 TimeTick 与 ScoreSoFar），再依次输出 NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 各分区，逐实体列出其状态字段。仅做格式组织与字段呈现，不改变仿真计算逻辑。

## Objective

提供标准化的 tick 状态快照结构
## Applicable Signals

- 需要输出或校验 tick 快照
- 需要按分区格式记录实体状态

## Contraindications

- 仅需内部计算无需对外快照

## Intervention Moves

- 先输出 GLOBAL 分区并填写 TimeTick 与 ScoreSoFar
- 按 NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 顺序输出各分区
- 逐实体列出其状态字段

## Workflow Steps

- 输出 GLOBAL 分区，包含 TimeTick 与 ScoreSoFar
- 输出 NODES 分区，列出各节点状态
- 输出 EDGES 分区，列出各边状态
- 输出 VEHICLES 分区，列出各车辆状态
- 输出 CONSIGNMENTS 分区，列出各货物状态
- 输出 INCIDENTS_ACTIVE 分区，列出当前生效事件

## Constraints

- 快照须按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 分区组织
- GLOBAL 分区须包含 TimeTick 与 ScoreSoFar

## Cautions

- 本技能仅为格式参考，不承担仿真执行或计算职责

## Output Contract

- 符合分区格式的快照文本，含 GLOBAL（TimeTick、ScoreSoFar）及各实体分区状态字段

## Example Therapist Responses

### Example 1

- Client/Input: tick 1 处理完成，V1 已装载 C1 并在 N1 空闲
- Therapist/Output: GLOBAL
TimeTick: 1
ScoreSoFar: 0
- Notes: 示例仅展示 GLOBAL 分区片段

## Triggers

- 需要输出或校验 tick 快照
- tick 处理结束需要记录状态

## Examples

### Example 1

Input:

  tick 1 处理完成，V1 已装载 C1 并在 N1 空闲

Output:

  GLOBAL
  TimeTick: 1
  ScoreSoFar: 0

Notes:

  示例仅展示 GLOBAL 分区片段
