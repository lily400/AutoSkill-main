---
id: "e77ec86f-ad27-599a-8f73-932756b4da4e"
name: "装卸作业工作量推进规则"
description: "在仿真每个 Loading/Unloading Phase 中，按车辆 HandlingRate 递减进行中装卸作业的 WorkUnits，并在 WorkUnits 归零或以下时于该 tick 结束时结算作业并更新货物状态。用于车辆已进入 LOADING/UNLOADING 状态后的作业推进阶段。"
version: "0.1.0"
tags:
  - "AFN"
  - "装卸作业"
  - "WorkUnits"
  - "HandlingRate"
  - "离散时间步"
  - "货物状态结算"
triggers:
  - "车辆状态为 LOADING 或 UNLOADING 且存在进行中的作业"
  - "进入每个 tick 的 Loading/Unloading Phase"
examples:
  - input: "VAN 装载作业，WorkUnits=5，进入 Loading Phase"
    output: "WorkUnits=3，作业未完成，车辆保持 LOADING"
    notes: "VAN HandlingRate=2"
  - input: "VAN 装载作业，WorkUnits=2，进入 Loading Phase"
    output: "WorkUnits=0，作业在该 tick 结束时完成，货物状态置为 ON_VEHICLE"
    notes: "归零即完成"
---

# 装卸作业工作量推进规则

在仿真每个 Loading/Unloading Phase 中，按车辆 HandlingRate 递减进行中装卸作业的 WorkUnits，并在 WorkUnits 归零或以下时于该 tick 结束时结算作业并更新货物状态。用于车辆已进入 LOADING/UNLOADING 状态后的作业推进阶段。

## Prompt

当车辆状态为 LOADING 或 UNLOADING 且存在进行中的作业时，在每个 tick 的 Loading/Unloading Phase 执行：1) 读取该作业当前 WorkUnits 与车辆类型的 HandlingRate（BIKE=1、VAN=2、MINI_TRUCK=3、TRUCK=4）；2) 将 WorkUnits 减去 HandlingRate；3) 若结果小于等于 0，则在该 tick 结束时完成作业：装载作业将相关货物状态置为 ON_VEHICLE，卸载作业将货物状态置为 DELIVERED，或在转移节点按场景规定置为 PENDING_AT_ORIGIN；4) 作业进行期间车辆不得移动或开始新作业。仅处理作业推进与结算，不涉及车辆移动或信号控制。

## Objective

在每个 Loading/Unloading Phase 正确递减 WorkUnits 并在归零时完成作业与更新货物状态
## Applicable Signals

- 车辆状态为 LOADING 或 UNLOADING
- 存在进行中的装卸作业且 WorkUnits 大于 0
- 当前处于 Loading/Unloading Phase

## Contraindications

- 车辆未开始装卸作业
- 作业已完成或 WorkUnits 已归零
- 车辆处于移动或其他非装卸状态

## Intervention Moves

- 按车辆类型确定 HandlingRate
- 将作业 WorkUnits 减去 HandlingRate
- WorkUnits 归零或以下时在 tick 结束时结算作业
- 装载完成将货物状态置为 ON_VEHICLE
- 卸载完成将货物状态置为 DELIVERED 或按场景在转移节点置为 PENDING_AT_ORIGIN

## Workflow Steps

- 确认车辆状态为 LOADING 或 UNLOADING 且作业进行中
- 读取作业当前 WorkUnits 与车辆类型对应 HandlingRate
- WorkUnits = WorkUnits - HandlingRate
- 若 WorkUnits <= 0，在该 tick 结束时完成作业并更新货物状态
- 作业进行期间保持车辆不可移动、不可开始新作业

## Constraints

- HandlingRate 固定为 BIKE=1、VAN=2、MINI_TRUCK=3、TRUCK=4 工作单位每 tick
- 作业 WorkUnits 等于该作业所处理货物 SizeUnits 之和
- 作业完成发生在 WorkUnits 归零或以下的那个 tick 结束时
- 作业进行中车辆不得移动或开始另一作业

## Cautions

- 卸载完成后的货物状态需依据是否为转移节点及场景规定区分 DELIVERED 与 PENDING_AT_ORIGIN
- 递减发生在每个后续 Loading/Unloading Phase，而非开始作业的同一 tick

## Output Contract

- 更新后的 WorkUnits 值；若作业完成，则输出货物状态（装载为 ON_VEHICLE，卸载为 DELIVERED 或 PENDING_AT_ORIGIN）及作业完成标记。

## Example Therapist Responses

### Example 1

- Client/Input: VAN 装载作业，WorkUnits=5，进入 Loading Phase
- Therapist/Output: WorkUnits=3，作业未完成，车辆保持 LOADING
- Notes: VAN HandlingRate=2

### Example 2

- Client/Input: VAN 装载作业，WorkUnits=2，进入 Loading Phase
- Therapist/Output: WorkUnits=0，作业在该 tick 结束时完成，货物状态置为 ON_VEHICLE
- Notes: 归零即完成

## Triggers

- 车辆状态为 LOADING 或 UNLOADING 且存在进行中的作业
- 进入每个 tick 的 Loading/Unloading Phase

## Examples

### Example 1

Input:

  VAN 装载作业，WorkUnits=5，进入 Loading Phase

Output:

  WorkUnits=3，作业未完成，车辆保持 LOADING

Notes:

  VAN HandlingRate=2

### Example 2

Input:

  VAN 装载作业，WorkUnits=2，进入 Loading Phase

Output:

  WorkUnits=0，作业在该 tick 结束时完成，货物状态置为 ON_VEHICLE

Notes:

  归零即完成
