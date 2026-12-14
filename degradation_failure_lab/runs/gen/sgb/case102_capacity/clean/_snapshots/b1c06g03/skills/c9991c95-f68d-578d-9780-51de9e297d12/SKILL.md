---
id: "c9991c95-f68d-578d-9780-51de9e297d12"
name: "AFN 状态快照构建"
description: "按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 分区构建某一 tick 的结构化仿真状态快照，用于输出或校验 AFN 仿真状态表示。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "仿真状态表示"
  - "结构化输出"
triggers:
  - "需要输出某一 tick 的完整仿真状态"
  - "需要校验快照分区是否齐全"
---

# AFN 状态快照构建

按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 分区构建某一 tick 的结构化仿真状态快照，用于输出或校验 AFN 仿真状态表示。

## Prompt

当需要输出或校验某一 tick 的 AFN 仿真状态表示时，按规定的分区结构组织快照：先写 GLOBAL 分区（TimeTick 当前 tick 索引、ScenarioName 场景名、ScoreSoFar 累计服务分数，可为暂定值），再依次补齐 NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 各分区。逐区检查是否齐全，缺失分区需显式标注而非省略。本技能只负责状态表示，不推进仿真。

## Objective

生成符合规定分区格式的 AFN 状态快照
## Applicable Signals

- 需要输出某一 tick 的完整仿真状态
- 需要校验快照分区是否齐全

## Contraindications

- 仅需单条边或单辆车的局部信息
- 需要推进仿真而非表示状态

## Intervention Moves

- 按 GLOBAL 分区填写 TimeTick、ScenarioName、ScoreSoFar
- 依次组织 NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 分区
- 逐区校验分区完整性并标注缺失项

## Workflow Steps

- 确定目标 tick 索引与场景名
- 构建 GLOBAL 分区：TimeTick、ScenarioName、ScoreSoFar（可为暂定值）
- 构建 NODES 分区
- 构建 EDGES 分区
- 构建 VEHICLES 分区
- 构建 CONSIGNMENTS 分区
- 构建 INCIDENTS_ACTIVE 分区
- 校验全部分区齐全并输出快照

## Constraints

- 快照必须包含 GLOBAL、NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 全部分区
- GLOBAL 分区必须包含 TimeTick、ScenarioName、ScoreSoFar 三项
- ScoreSoFar 允许为暂定值

## Cautions

- 本技能仅表示状态，不推进仿真或修改状态
- 缺失分区应显式标注，不得静默省略

## Output Contract

- 包含全部分区的结构化状态快照

## Triggers

- 需要输出某一 tick 的完整仿真状态
- 需要校验快照分区是否齐全
