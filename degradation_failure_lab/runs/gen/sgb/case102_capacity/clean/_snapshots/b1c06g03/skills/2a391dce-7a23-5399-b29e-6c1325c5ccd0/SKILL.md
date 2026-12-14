---
id: "2a391dce-7a23-5399-b29e-6c1325c5ccd0"
name: "AFN 状态快照解析"
description: "按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 六段结构读取并校验 AFN 仿真状态快照，用于每个 tick 的决策前状态解析。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "结构化解析"
  - "状态表示"
triggers:
  - "需要读取某一 tick 的仿真状态"
  - "需要确认快照各段字段是否完整"
examples:
  - input: "GLOBAL\nTimeTick: 0\nScenarioName: Morning Rush\nScoreSoFar: 0"
    output: "GLOBAL 段解析：TimeTick=0，ScenarioName=Morning Rush，ScoreSoFar=0（暂定）；字段完整"
    notes: "GLOBAL 段示例"
  - input: "NODES\nN1 DEPOT PackagesAtNode: [C1, C2] ParkingVehicles: [V1, V2]\nN2 HUB PackagesAtNode: [] ParkingVehicles: []"
    output: "NODES 段解析：N1(DEPOT) 等待包裹[C1,C2]、停放车辆[V1,V2]；N2(HUB) 无包裹无车辆；字段完整"
    notes: "NODES 段示例"
---

# AFN 状态快照解析

按 GLOBAL/NODES/EDGES/VEHICLES/CONSIGNMENTS/INCIDENTS_ACTIVE 六段结构读取并校验 AFN 仿真状态快照，用于每个 tick 的决策前状态解析。

## Prompt

读取给定 tick 的 AFN 状态快照，按六段结构逐段解析：GLOBAL（TimeTick、ScenarioName、ScoreSoFar）、NODES（NodeID、NodeType、PackagesAtNode、ParkingVehicles）、EDGES（EdgeID、Status、Occupancy）、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE。对每段检查字段是否齐全，输出解析后的状态对象与字段完整性检查结果。仅做状态读取与校验，不做决策或执行。

## Objective

将结构化状态快照解析为可用的仿真状态对象
## Applicable Signals

- 提供了某一 tick 的结构化快照文本
- 需要核对快照六段字段完整性

## Contraindications

- 仅有自然语言场景描述而无快照结构

## Intervention Moves

- 按六段顺序逐段读取
- 逐段核对必需字段
- 汇总缺失或异常字段

## Workflow Steps

- 定位快照中的六个段：GLOBAL、NODES、EDGES、VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE
- 解析 GLOBAL 段的 TimeTick、ScenarioName、ScoreSoFar
- 解析 NODES 段各节点的 NodeID、NodeType、PackagesAtNode、ParkingVehicles
- 解析 EDGES 段各边的 EdgeID、Status、Occupancy
- 解析 VEHICLES、CONSIGNMENTS、INCIDENTS_ACTIVE 段
- 对每段执行字段完整性检查并记录缺失项
- 输出解析后的六段状态对象及完整性检查结果

## Constraints

- 仅解析与校验，不进行决策或执行动作
- 以快照中实际存在的段与字段为准，不臆造缺失内容

## Cautions

- ScoreSoFar 可能为暂定值，需标注其临时性
- 字段缺失时应显式报告而非静默补全

## Output Contract

- 解析后的六段状态对象及字段完整性检查结果

## Example Therapist Responses

### Example 1

- Client/Input: GLOBAL
TimeTick: 0
ScenarioName: Morning Rush
ScoreSoFar: 0
- Therapist/Output: GLOBAL 段解析：TimeTick=0，ScenarioName=Morning Rush，ScoreSoFar=0（暂定）；字段完整
- Notes: GLOBAL 段示例

### Example 2

- Client/Input: NODES
N1 DEPOT PackagesAtNode: [C1, C2] ParkingVehicles: [V1, V2]
N2 HUB PackagesAtNode: [] ParkingVehicles: []
- Therapist/Output: NODES 段解析：N1(DEPOT) 等待包裹[C1,C2]、停放车辆[V1,V2]；N2(HUB) 无包裹无车辆；字段完整
- Notes: NODES 段示例

## Triggers

- 需要读取某一 tick 的仿真状态
- 需要确认快照各段字段是否完整

## Examples

### Example 1

Input:

  GLOBAL
  TimeTick: 0
  ScenarioName: Morning Rush
  ScoreSoFar: 0

Output:

  GLOBAL 段解析：TimeTick=0，ScenarioName=Morning Rush，ScoreSoFar=0（暂定）；字段完整

Notes:

  GLOBAL 段示例

### Example 2

Input:

  NODES
  N1 DEPOT PackagesAtNode: [C1, C2] ParkingVehicles: [V1, V2]
  N2 HUB PackagesAtNode: [] ParkingVehicles: []

Output:

  NODES 段解析：N1(DEPOT) 等待包裹[C1,C2]、停放车辆[V1,V2]；N2(HUB) 无包裹无车辆；字段完整

Notes:

  NODES 段示例
