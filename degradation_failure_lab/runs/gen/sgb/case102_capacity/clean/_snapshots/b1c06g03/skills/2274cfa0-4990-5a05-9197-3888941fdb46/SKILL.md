---
id: "2274cfa0-4990-5a05-9197-3888941fdb46"
name: "车辆状态快照字段校验"
description: "按 VEHICLES 段规范校验每辆车的状态条目是否包含必需字段（VehicleID、VehicleType、LocationType、LocationID、边上的 RemainingTravelTime、Status、LoadUnitsUsed、OnboardConsignments），用于状态快照的生成或解析。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "状态快照"
  - "字段校验"
  - "VEHICLES"
  - "AFN"
triggers:
  - "需要生成或解析 VEHICLES 段状态快照"
  - "校验车辆条目字段是否缺失"
  - "核对车辆条目 LocationType 与 RemainingTravelTime 的一致性"
  - "校验车辆记录是否满足字段规范"
  - "检查车辆位置类型与在边剩余行驶时间是否一致"
  - "需要生成或读取 VEHICLES 段状态快照"
  - "解析状态快照中的车辆条目"
examples:
  - input: "EDGES\nE1 Status: OPEN Occupancy: []\nE2 Status: OPEN Occupancy: []"
    output: "非 VEHICLES 段内容，不属于本技能校验范围"
    notes: "EDGES 段应交给边状态校验，而非车辆条目校验"
---

# 车辆状态快照字段校验

按 VEHICLES 段规范校验每辆车的状态条目是否包含必需字段（VehicleID、VehicleType、LocationType、LocationID、边上的 RemainingTravelTime、Status、LoadUnitsUsed、OnboardConsignments），用于状态快照的生成或解析。

## Prompt

对 VEHICLES 段中的每个车辆条目逐项核对必需字段：VehicleID、VehicleType、LocationType（取值 NODE 或 EDGE）、LocationID（NodeID 或 EdgeID）、Status、LoadUnitsUsed、OnboardConsignments（ConsignmentID 列表）。当 LocationType 为 EDGE 时，额外要求存在 RemainingTravelTime；当 LocationType 为 NODE 时，不要求 RemainingTravelTime。输出字段完整且合规的车辆条目清单，并标注缺失或不合规的字段。

## Objective

确保车辆状态快照条目字段完整且符合规范
## Applicable Signals

- 正在生成或解析 VEHICLES 段状态快照
- 车辆条目疑似缺少必需字段
- 需要确认边上的车辆是否带有 RemainingTravelTime
- 正在构造或读取 VEHICLES 段
- 车辆条目字段可能缺失
- 车辆位于边上但缺少剩余行驶时间
- 需要生成或读取 VEHICLES 段状态快照
- 校验车辆条目字段是否缺失

## Contraindications

- 处理节点、边或货物等其他段
- 需要仿真推进逻辑而非字段校验
- 处理非车辆实体（节点、边、货物）的记录
- 与车辆状态无关的节点或边配置
- 需要推演仿真结果而非校验格式

## Intervention Moves

- 逐条列出车辆条目的必需字段
- 核对 LocationType 取值是否在 {NODE, EDGE} 内
- 当 LocationType 为 EDGE 时检查 RemainingTravelTime 是否存在
- 标记缺失或不合规字段并输出合规条目清单
- 逐条列出车辆记录并核对必需字段
- 检查 LocationType 取值是否为 NODE 或 EDGE
- 当 LocationType 为 EDGE 时确认存在 RemainingTravelTime
- 标记不合规条目并说明缺失或不一致之处
- 逐条核对必填字段是否存在
- 按 LocationType 判断是否需要 RemainingTravelTime
- 核对 LocationID 与 LocationType 的一致性
- 标注缺失或不一致字段并输出清单

## Workflow Steps

- 读取 VEHICLES 段中的每个车辆条目
- 核对 VehicleID、VehicleType、LocationType、LocationID、Status、LoadUnitsUsed、OnboardConsignments 是否齐全
- 校验 LocationType 取值属于 {NODE, EDGE}
- 若 LocationType 为 EDGE，确认存在 RemainingTravelTime
- 输出字段完整且合规的车辆条目清单，并标注缺失或不合规项
- 读取 VEHICLES 段中的每条车辆条目
- 核对 VehicleID、VehicleType、LocationType、LocationID、Status、LoadUnitsUsed、OnboardConsignments 是否存在
- 验证 LocationType 取值属于 {NODE, EDGE}
- 汇总通过校验的条目与不合规条目清单
- 读取每条车辆状态条目
- 核对必填字段：VehicleID、VehicleType、LocationType、LocationID、Status、LoadUnitsUsed、OnboardConsignments
- 若 LocationType 为 EDGE，核对 RemainingTravelTime 是否存在
- 核对 LocationID 与 LocationType 一致
- 输出字段齐全且一致的条目清单，并标注问题字段

## Constraints

- 仅覆盖 VEHICLES 段的车辆条目字段校验
- LocationType 取值必须为 NODE 或 EDGE
- RemainingTravelTime 仅在车辆位于边上时要求
- 仅适用于 VEHICLES 段车辆条目
- LocationType 取值限定为 NODE 或 EDGE
- RemainingTravelTime 仅在车辆位于边上时适用
- LocationType 取值仅限 NODE 或 EDGE
- LocationID 必须为 NodeID 或 EdgeID，且与 LocationType 对应

## Cautions

- 不要将节点、边或货物段的字段要求混入车辆条目校验
- 不要在本技能内执行仿真推进或冲突处理
- 不涉及仿真推进或冲突处理逻辑
- 字段校验通过不代表仿真状态在语义上正确
- 仅做字段级格式校验，不推演仿真结果
- 不涉及信号控制或节点边配置

## Output Contract

- 字段完整且合规的车辆状态条目清单，缺失或不合规字段被明确标注
- 一份通过字段完整性检查的车辆状态条目清单，并标注任何缺失字段或位置信息不一致的条目
- 一份字段齐全、位置类型与位置ID一致的车辆状态条目清单，并标注缺失或不一致的字段

## Example Therapist Responses

### Example 1

- Client/Input: EDGES
E1 Status: OPEN Occupancy: []
E2 Status: OPEN Occupancy: []
- Therapist/Output: 非 VEHICLES 段内容，不属于本技能校验范围
- Notes: EDGES 段应交给边状态校验，而非车辆条目校验

## Triggers

- 需要生成或解析 VEHICLES 段状态快照
- 校验车辆条目字段是否缺失
- 核对车辆条目 LocationType 与 RemainingTravelTime 的一致性
- 校验车辆记录是否满足字段规范
- 检查车辆位置类型与在边剩余行驶时间是否一致
- 需要生成或读取 VEHICLES 段状态快照
- 解析状态快照中的车辆条目

## Examples

### Example 1

Input:

  EDGES
  E1 Status: OPEN Occupancy: []
  E2 Status: OPEN Occupancy: []

Output:

  非 VEHICLES 段内容，不属于本技能校验范围

Notes:

  EDGES 段应交给边状态校验，而非车辆条目校验
