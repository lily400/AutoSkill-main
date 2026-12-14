---
id: "be762c5e-a4da-5f3e-b290-c781edb8108b"
name: "AFN 节点与边条目编码"
description: "按字段规范编码 AFN 仿真快照中的节点条目（NodeID、NodeType、PackagesAtNode、ParkingVehicles）与边条目（EdgeID、Status、Occupancy），用于填充 NODES 与 EDGES 分区。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "字段编码"
  - "NODES"
  - "EDGES"
triggers:
  - "需要填写快照的 NODES 分区"
  - "需要填写快照的 EDGES 分区"
  - "需要按字段规范编码节点或边记录"
examples:
  - input: "节点 N1 为 DEPOT，等待包裹 C1、C2，停靠车辆 V1、V2"
    output: "N1 DEPOT PackagesAtNode: [C1, C2] ParkingVehicles: [V1, V2]"
  - input: "节点 N2 为 HUB，无等待包裹与停靠车辆"
    output: "N2 HUB PackagesAtNode: [] ParkingVehicles: []"
---

# AFN 节点与边条目编码

按字段规范编码 AFN 仿真快照中的节点条目（NodeID、NodeType、PackagesAtNode、ParkingVehicles）与边条目（EdgeID、Status、Occupancy），用于填充 NODES 与 EDGES 分区。

## Prompt

当需要为 AFN 状态快照填写 NODES 或 EDGES 分区时，按字段规范逐条编码记录：
- 节点条目：NodeID、NodeType、PackagesAtNode（当前等待的 ConsignmentID 列表）、ParkingVehicles（当前停靠的 VehicleID 列表）。
- 边条目：EdgeID、Status（OPEN 或 CLOSED）、Occupancy（形如 (VehicleID, RemainingTravelTime) 的条目列表）。
保持字段名与取值格式一致，空列表用 [] 表示。仅做字段级编码，不推断车辆行驶或信号逻辑。

## Objective

正确编码节点与边的字段条目
## Applicable Signals

- 需要填写 NODES 或 EDGES 分区条目
- 已有节点或边的原始数据待格式化为快照条目

## Contraindications

- 需要处理车辆行驶或信号逻辑时
- 需要计算评分或目标时

## Intervention Moves

- 按 NodeID、NodeType、PackagesAtNode、ParkingVehicles 顺序编码节点条目
- 按 EdgeID、Status、Occupancy 顺序编码边条目
- 将 Occupancy 条目写为 (VehicleID, RemainingTravelTime) 形式
- 空列表以 [] 表示

## Workflow Steps

- 确认目标分区为 NODES 或 EDGES
- 对每个节点填写 NodeID、NodeType、PackagesAtNode、ParkingVehicles
- 对每条边填写 EdgeID、Status（OPEN/CLOSED）、Occupancy 列表
- 检查字段完整性与格式一致性

## Constraints

- Status 仅取 OPEN 或 CLOSED
- Occupancy 条目必须为 (VehicleID, RemainingTravelTime) 形式
- PackagesAtNode 与 ParkingVehicles 为 ID 列表

## Cautions

- 仅做字段编码，不推断行驶或信号行为
- 保持字段名与示例格式一致

## Output Contract

- 字段完整的节点与边条目列表，可直接填入快照的 NODES 与 EDGES 分区

## Example Therapist Responses

### Example 1

- Client/Input: 节点 N1 为 DEPOT，等待包裹 C1、C2，停靠车辆 V1、V2
- Therapist/Output: N1 DEPOT PackagesAtNode: [C1, C2] ParkingVehicles: [V1, V2]

### Example 2

- Client/Input: 节点 N2 为 HUB，无等待包裹与停靠车辆
- Therapist/Output: N2 HUB PackagesAtNode: [] ParkingVehicles: []

## Triggers

- 需要填写快照的 NODES 分区
- 需要填写快照的 EDGES 分区
- 需要按字段规范编码节点或边记录

## Examples

### Example 1

Input:

  节点 N1 为 DEPOT，等待包裹 C1、C2，停靠车辆 V1、V2

Output:

  N1 DEPOT PackagesAtNode: [C1, C2] ParkingVehicles: [V1, V2]

### Example 2

Input:

  节点 N2 为 HUB，无等待包裹与停靠车辆

Output:

  N2 HUB PackagesAtNode: [] ParkingVehicles: []
