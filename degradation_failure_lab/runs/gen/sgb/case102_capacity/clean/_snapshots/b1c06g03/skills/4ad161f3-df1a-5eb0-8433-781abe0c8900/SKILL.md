---
id: "4ad161f3-df1a-5eb0-8433-781abe0c8900"
name: "托运单状态快照字段规范"
description: "规定 CONSIGNMENTS 段中每条托运单必须包含的字段（ConsignmentID、Status、CurrentNode、AssignedVehicleID、DeliveredTime）及其条件出现规则，用于生成或校验状态快照。"
version: "0.1.0"
tags:
  - "AFN"
  - "状态快照"
  - "托运单"
  - "字段规范"
  - "knowledge_reference"
triggers:
  - "需要输出或校验 CONSIGNMENTS 段快照"
  - "需要确定某状态下应包含哪些托运单字段"
---

# 托运单状态快照字段规范

规定 CONSIGNMENTS 段中每条托运单必须包含的字段（ConsignmentID、Status、CurrentNode、AssignedVehicleID、DeliveredTime）及其条件出现规则，用于生成或校验状态快照。

## Prompt

在生成或校验 CONSIGNMENTS 段快照时，逐条检查每个托运单条目是否包含 ConsignmentID 与 Status 两个必备字段；当 Status 为 PENDING_AT_ORIGIN 或处于中间节点等待时，须包含 CurrentNode；当存在分配车辆时须包含 AssignedVehicleID；当已送达时须包含 DeliveredTime。仅依据本规范核对字段，不推断其他段结构或仿真逻辑。

## Objective

确保托运单状态快照字段完整且按状态条件填写
## Applicable Signals

- 正在编写或审阅 CONSIGNMENTS 段
- 托运单条目缺少字段或字段与状态不匹配

## Contraindications

- 需要定义车辆或节点段字段
- 需要描述仿真更新顺序或冲突处理逻辑

## Intervention Moves

- 列出必备字段 ConsignmentID 与 Status
- 按状态条件补充 CurrentNode、AssignedVehicleID、DeliveredTime
- 核对字段与状态的一致性

## Workflow Steps

- 确认当前处理的是 CONSIGNMENTS 段条目
- 为每条托运单填写 ConsignmentID 与 Status
- 若 Status 为 PENDING_AT_ORIGIN 或在中间节点等待，填写 CurrentNode
- 若存在分配车辆，填写 AssignedVehicleID
- 若已送达，填写 DeliveredTime
- 复核字段与状态条件是否一致

## Constraints

- 仅覆盖 CONSIGNMENTS 段字段规范
- 字段须按状态条件出现，不得无条件填充

## Cautions

- 不要将本规范扩展到车辆段或节点段字段
- 不要据此推断仿真更新顺序或冲突处理逻辑

## Output Contract

- 符合字段规范的 CONSIGNMENTS 段快照，每条托运单包含 ConsignmentID、Status 及按状态条件出现的 CurrentNode、AssignedVehicleID、DeliveredTime。

## Triggers

- 需要输出或校验 CONSIGNMENTS 段快照
- 需要确定某状态下应包含哪些托运单字段
