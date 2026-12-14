---
id: "339777a0-8162-5e19-821a-e3c651d91c48"
name: "AFN 状态快照构建"
description: "按固定六分区（GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE）组织并输出某一 tick 的 AFN 仿真状态快照，用于生成或校验状态表示。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "状态表示"
  - "结构化格式"
triggers:
  - "需要输出某 tick 的完整仿真状态"
  - "需要校验快照分区是否齐全"
examples:
  - input: "输出 tick 0 的 Morning Rush 状态快照"
    output: "GLOBAL\nTimeTick: 0\nScenarioName: Morning Rush\nScoreSoFar: 0"
    notes: "GLOBAL 分区示例"
---

# AFN 状态快照构建

按固定六分区（GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE）组织并输出某一 tick 的 AFN 仿真状态快照，用于生成或校验状态表示。

## Prompt

当需要输出或校验某一 tick 的完整 AFN 仿真状态时，按固定六分区结构组织快照：GLOBAL、NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE。逐分区填充字段，确保分区齐全、字段命名与规范一致，最后核对六个分区是否全部存在。

## Objective

生成符合 AFN 规范的结构化状态快照
## Applicable Signals

- 需要输出某 tick 的完整仿真状态
- 需要校验快照分区是否齐全

## Contraindications

- 仅需单条边或单辆车的局部信息

## Intervention Moves

- 按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 六分区组织快照
- GLOBAL 分区填写 TimeTick、ScenarioName、ScoreSoFar
- NODES 分区每条包含 NodeID、NodeType、PackagesAtNode、ParkingVehicles
- EDGES 分区每条包含 EdgeID、Status（OPEN/CLOSED）、Occupancy（VehicleID, RemainingTravelTime）

## Workflow Steps

- 确认目标 tick 与场景名称
- 构建 GLOBAL 分区：TimeTick、ScenarioName、ScoreSoFar
- 构建 NODES 分区：NodeID、NodeType、PackagesAtNode、ParkingVehicles
- 构建 EDGES 分区：EdgeID、Status、Occupancy
- 构建 VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 分区
- 核对六个分区齐全且字段命名一致

## Constraints

- 快照必须包含全部六个分区
- 字段命名须与规范一致（如 TimeTick、ScoreSoFar、PackagesAtNode、ParkingVehicles、Occupancy）
- Edge 的 Status 取值限定为 OPEN 或 CLOSED

## Cautions

- ScoreSoFar 可能为暂定值，需标注其暂定性质

## Output Contract

- 包含六个分区（GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE）的结构化状态快照

## Example Therapist Responses

### Example 1

- Client/Input: 输出 tick 0 的 Morning Rush 状态快照
- Therapist/Output: GLOBAL
TimeTick: 0
ScenarioName: Morning Rush
ScoreSoFar: 0
- Notes: GLOBAL 分区示例

## Triggers

- 需要输出某 tick 的完整仿真状态
- 需要校验快照分区是否齐全

## Examples

### Example 1

Input:

  输出 tick 0 的 Morning Rush 状态快照

Output:

  GLOBAL
  TimeTick: 0
  ScenarioName: Morning Rush
  ScoreSoFar: 0

Notes:

  GLOBAL 分区示例
