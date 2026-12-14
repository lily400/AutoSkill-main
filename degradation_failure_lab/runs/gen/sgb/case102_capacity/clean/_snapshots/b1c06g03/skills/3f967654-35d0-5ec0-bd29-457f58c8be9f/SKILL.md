---
id: "3f967654-35d0-5ec0-bd29-457f58c8be9f"
name: "货运单状态字段记录规范"
description: "规定货运单（Consignment）条目应包含的字段集合及其状态条件，用于生成或校验状态快照中的 CONSIGNMENTS 段。当需要输出或核对货运单条目字段完整性时使用。"
version: "0.1.0"
tags:
  - "货运单"
  - "状态快照"
  - "字段规范"
  - "CONSIGNMENTS"
triggers:
  - "需要生成 CONSIGNMENTS 状态段"
  - "需要校验货运单条目字段是否缺失"
  - "核对货运单字段与状态条件一致性"
---

# 货运单状态字段记录规范

规定货运单（Consignment）条目应包含的字段集合及其状态条件，用于生成或校验状态快照中的 CONSIGNMENTS 段。当需要输出或核对货运单条目字段完整性时使用。

## Prompt

依据货运单字段规范生成或校验 CONSIGNMENTS 段条目：每条条目包含 ConsignmentID、Status；当状态为 PENDING_AT_ORIGIN 或在中转节点等待时包含 CurrentNode；当存在分配车辆时包含 AssignedVehicleID；当已送达时包含 DeliveredTime。逐条核对字段与状态条件是否一致，缺失或多余字段需标注。

## Objective

确保货运单条目字段完整且与状态条件一致
## Applicable Signals

- 输出或校验 CONSIGNMENTS 段
- 货运单条目字段缺失或不一致

## Contraindications

- 与货运单无关的节点或边状态输出

## Intervention Moves

- 列出必备字段 ConsignmentID 与 Status
- 按状态条件补充 CurrentNode、AssignedVehicleID、DeliveredTime
- 逐条核对字段与状态一致性

## Workflow Steps

- 确认条目对应的货运单标识与状态
- 写入 ConsignmentID 与 Status
- 若状态为 PENDING_AT_ORIGIN 或在中转节点等待，写入 CurrentNode
- 若存在分配车辆，写入 AssignedVehicleID
- 若已送达，写入 DeliveredTime
- 核对字段与状态条件一致，标注缺失或多余字段

## Constraints

- 字段集合限于 ConsignmentID、Status、CurrentNode、AssignedVehicleID、DeliveredTime
- 条件字段仅在对应状态成立时出现

## Cautions

- CurrentNode 仅在 PENDING_AT_ORIGIN 或中转节点等待时出现
- AssignedVehicleID 与 DeliveredTime 为条件字段，不应无条件填写

## Output Contract

- 符合字段规范的货运单条目列表，每条条目字段完整且与状态条件一致

## Triggers

- 需要生成 CONSIGNMENTS 状态段
- 需要校验货运单条目字段是否缺失
- 核对货运单字段与状态条件一致性
