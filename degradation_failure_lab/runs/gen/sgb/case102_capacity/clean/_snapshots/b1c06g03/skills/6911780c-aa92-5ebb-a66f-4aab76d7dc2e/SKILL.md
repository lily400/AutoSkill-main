---
id: "6911780c-aa92-5ebb-a66f-4aab76d7dc2e"
name: "GLOBAL 分区字段填充"
description: "在构建或补全 AFN 仿真状态快照时，填充 GLOBAL 分区的全局元信息字段（TimeTick、ScenarioName、ScoreSoFar）。仅处理全局元信息，不涉及节点、边、车辆等明细分区。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "GLOBAL"
  - "字段填充"
triggers:
  - "快照缺少全局元信息"
  - "需要更新 TimeTick、ScenarioName 或 ScoreSoFar"
  - "构建快照的 GLOBAL 段"
---

# GLOBAL 分区字段填充

在构建或补全 AFN 仿真状态快照时，填充 GLOBAL 分区的全局元信息字段（TimeTick、ScenarioName、ScoreSoFar）。仅处理全局元信息，不涉及节点、边、车辆等明细分区。

## Prompt

当需要构建或更新快照的全局元信息时，按以下步骤填写 GLOBAL 分区：
1. 写入 TimeTick：当前 tick 索引。
2. 写入 ScenarioName：场景名称（如 "Morning Rush"）。
3. 写入 ScoreSoFar：当前累计服务分数（可能为暂定值）。
仅输出 GLOBAL 段，不扩展到其他分区。

## Objective

正确填写 GLOBAL 分区三个字段
## Applicable Signals

- 快照缺少或需更新全局元信息
- 需要输出当前 tick 索引、场景名或累计分数

## Contraindications

- 处理节点、边或车辆明细
- 需要填写非 GLOBAL 分区内容

## Intervention Moves

- 填写 TimeTick 为当前 tick 索引
- 填写 ScenarioName 为场景名称
- 填写 ScoreSoFar 为当前累计服务分数（可为暂定值）

## Workflow Steps

- 确定当前 tick 索引并写入 TimeTick
- 确定场景名称并写入 ScenarioName
- 确定当前累计服务分数并写入 ScoreSoFar（标注暂定如适用）

## Constraints

- 仅限 GLOBAL 分区三个字段
- ScoreSoFar 可为暂定值，需如实反映当前累计状态

## Cautions

- ScoreSoFar 可能为暂定值，不应视为最终分数

## Output Contract

- 含 TimeTick、ScenarioName、ScoreSoFar 的 GLOBAL 段

## Triggers

- 快照缺少全局元信息
- 需要更新 TimeTick、ScenarioName 或 ScoreSoFar
- 构建快照的 GLOBAL 段
