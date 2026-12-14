---
id: "9ffd54f4-20ab-5d03-945d-16a934c0e8ad"
name: "车辆实体与速度参数建模"
description: "按 AFN 规则定义车辆实体的完整属性集（VehicleID、类型、容量、归属、位置、载重、状态），并依据车型速度乘数推导边上的行驶时间。用于初始化或校验仿真中的车辆对象。"
version: "0.1.0"
tags:
  - "车辆建模"
  - "速度乘数"
  - "行驶时间"
  - "实体属性"
  - "AFN"
  - "实体字段"
triggers:
  - "需要创建或校验车辆对象属性"
  - "需要计算某车型在某边上的行驶时间"
  - "需要创建或校验车辆对象字段"
  - "需要计算某车型在边上的行驶时间"
  - "需要确认车型对应的速度乘数"
examples:
  - input: "创建一辆 VAN，容量 10，归属某仓库节点，当前在节点空闲"
    output: "VehicleType=VAN，CapacityUnits=10，HomeDepot=仓库节点，CurrentLocation=节点，LoadUnitsUsed=0，Status=IDLE_AT_NODE；行驶时间乘数=1.0"
    notes: "VAN 乘数为 1.0"
  - input: "计算 TRUCK 在某边上的行驶时间"
    output: "应用 TRUCK 速度乘数 0.8 推导该边行驶时间"
    notes: "TRUCK 乘数为 0.8"
  - input: "为一辆 VAN 建立车辆记录，位于某边上，剩余行驶时间待定"
    output: "VehicleType=VAN，乘数 1.0，按 R16 公式计算边行驶时间"
    notes: "VAN 与 MINI_TRUCK 乘数相同"
  - input: "为一辆 BIKE 计算边行驶时间"
    output: "使用乘数 1.5 代入 R16 公式"
    notes: "BIKE 乘数最大，行驶时间最长"
---

# 车辆实体与速度参数建模

按 AFN 规则定义车辆实体的完整属性集（VehicleID、类型、容量、归属、位置、载重、状态），并依据车型速度乘数推导边上的行驶时间。用于初始化或校验仿真中的车辆对象。

## Prompt

为每辆车建立符合规范的属性记录：VehicleID（唯一）、VehicleType（BIKE/VAN/TRUCK/MINI_TRUCK）、CapacityUnits（整数>=1）、HomeDepot（节点）、CurrentLocation（节点含可选停车位，或边含 RemainingTravelTime）、LoadUnitsUsed（整数）及当前在车上的已分配货物列表、Status（IDLE_AT_NODE/MOVING/LOADING/UNLOADING/OFFLINE）。计算行驶时间时应用车型速度乘数：BIKE 1.5、VAN 1.0、MINI_TRUCK 1.0、TRUCK 0.8。仅处理车辆实体建模与行驶时间推导，不涉及信号、事件或实体排序逻辑。

## Objective

为每辆车建立符合规范的属性记录并正确推导行驶时间
## Applicable Signals

- 需要创建或校验车辆对象属性
- 需要计算某车型在某边上的行驶时间
- 需要创建或校验车辆对象字段
- 需要计算某车型在边上的行驶时间

## Contraindications

- 需要处理信号或事件逻辑
- 需要排序多个实体时（应使用规范排序规则）
- 涉及信号灯或容量冲突处理
- 仅需包件装载逻辑

## Intervention Moves

- 枚举车辆全部必填属性并逐项赋值
- 校验 VehicleType 属于允许集合且 CapacityUnits>=1
- 按车型速度乘数计算边上的行驶时间
- 按 R14 列出并填写车辆必填字段
- 按 R15 查表取车型行驶时间乘数
- 按 R16 的行驶时间公式计算边行驶时间

## Workflow Steps

- 确定 VehicleID 并确保唯一
- 指定 VehicleType 并校验属于 {BIKE, VAN, TRUCK, MINI_TRUCK}
- 设置 CapacityUnits（整数>=1）与 HomeDepot
- 记录 CurrentLocation：节点（NodeID 加可选停车位）或边（EdgeID 加 RemainingTravelTime）
- 记录 LoadUnitsUsed 及当前在车上的已分配货物列表
- 设置 Status 属于 {IDLE_AT_NODE, MOVING, LOADING, UNLOADING, OFFLINE}
- 按车型速度乘数（BIKE 1.5、VAN 1.0、MINI_TRUCK 1.0、TRUCK 0.8）推导边上的行驶时间
- 确认车辆类型属于 {BIKE, VAN, TRUCK, MINI_TRUCK}
- 填写 VehicleID、VehicleType、CapacityUnits（整数且 >= 1）、HomeDepot
- 确定 CurrentLocation：节点（NodeID 加可选停车位）或边（EdgeID 加 RemainingTravelTime）
- 填写 LoadUnitsUsed 及当前在车上的已分配包件列表
- 设置 Status 为 {IDLE_AT_NODE, MOVING, LOADING, UNLOADING, OFFLINE} 之一
- 按车型取行驶时间乘数并计算边行驶时间

## Constraints

- VehicleID 必须唯一
- VehicleType 必须属于 {BIKE, VAN, TRUCK, MINI_TRUCK}
- CapacityUnits 必须为整数且>=1
- Status 必须属于 {IDLE_AT_NODE, MOVING, LOADING, UNLOADING, OFFLINE}
- CurrentLocation 只能是节点（含可选停车位）或边（含 RemainingTravelTime）之一
- CapacityUnits 必须为整数且 >= 1
- CurrentLocation 只能是节点或边两种形式之一

## Cautions

- 本技能不处理信号、事件或实体排序逻辑，遇到此类需求应转交相应规则
- 速度乘数仅按车型取值，不得自行推断其他乘数
- 行驶时间乘数：BIKE 1.5、VAN 1.0、MINI_TRUCK 1.0、TRUCK 0.8
- 本技能不覆盖信号灯、容量冲突与装载逻辑

## Output Contract

- 一份字段完整、速度乘数应用正确的车辆属性与行驶时间记录
- 字段完整的车辆记录及按车型乘数得出的行驶时间值

## Example Therapist Responses

### Example 1

- Client/Input: 创建一辆 VAN，容量 10，归属某仓库节点，当前在节点空闲
- Therapist/Output: VehicleType=VAN，CapacityUnits=10，HomeDepot=仓库节点，CurrentLocation=节点，LoadUnitsUsed=0，Status=IDLE_AT_NODE；行驶时间乘数=1.0
- Notes: VAN 乘数为 1.0

### Example 2

- Client/Input: 计算 TRUCK 在某边上的行驶时间
- Therapist/Output: 应用 TRUCK 速度乘数 0.8 推导该边行驶时间
- Notes: TRUCK 乘数为 0.8

### Example 3

- Client/Input: 为一辆 VAN 建立车辆记录，位于某边上，剩余行驶时间待定
- Therapist/Output: VehicleType=VAN，乘数 1.0，按 R16 公式计算边行驶时间
- Notes: VAN 与 MINI_TRUCK 乘数相同

## Triggers

- 需要创建或校验车辆对象属性
- 需要计算某车型在某边上的行驶时间
- 需要创建或校验车辆对象字段
- 需要计算某车型在边上的行驶时间
- 需要确认车型对应的速度乘数

## Examples

### Example 1

Input:

  创建一辆 VAN，容量 10，归属某仓库节点，当前在节点空闲

Output:

  VehicleType=VAN，CapacityUnits=10，HomeDepot=仓库节点，CurrentLocation=节点，LoadUnitsUsed=0，Status=IDLE_AT_NODE；行驶时间乘数=1.0

Notes:

  VAN 乘数为 1.0

### Example 2

Input:

  计算 TRUCK 在某边上的行驶时间

Output:

  应用 TRUCK 速度乘数 0.8 推导该边行驶时间

Notes:

  TRUCK 乘数为 0.8

### Example 3

Input:

  为一辆 VAN 建立车辆记录，位于某边上，剩余行驶时间待定

Output:

  VehicleType=VAN，乘数 1.0，按 R16 公式计算边行驶时间

Notes:

  VAN 与 MINI_TRUCK 乘数相同
