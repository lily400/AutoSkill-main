---
id: "407180b4-5605-5ce6-9902-b568af2e4f84"
name: "装卸作业工作量推进规则"
description: "在车辆已进入 LOADING 或 UNLOADING 状态后，按车辆 HandlingRate 逐 tick 递减装卸作业的 WorkUnits，并在 WorkUnits 归零或以下时于该 tick 末完成作业并更新货物状态。用于模拟 START_LOADING/START_UNLOADING 之后的装卸阶段推进。"
version: "0.1.0"
tags:
  - "AFN"
  - "装卸"
  - "WorkUnits"
  - "HandlingRate"
  - "tick推进"
  - "货物状态"
triggers:
  - "车辆状态为 LOADING"
  - "车辆状态为 UNLOADING"
  - "需要计算某 tick 装卸作业剩余 WorkUnits"
  - "需要判定装卸作业是否在本 tick 完成"
examples:
  - input: "VAN 在 tick t 开始装载，货物 SizeUnits 之和为 5，HandlingRate=2"
    output: "后续每 tick WorkUnits 递减 2；当递减至 ≤0 的 tick 末，货物状态置为 ON_VEHICLE"
    notes: "作业进行期间车辆不可移动"
---

# 装卸作业工作量推进规则

在车辆已进入 LOADING 或 UNLOADING 状态后，按车辆 HandlingRate 逐 tick 递减装卸作业的 WorkUnits，并在 WorkUnits 归零或以下时于该 tick 末完成作业并更新货物状态。用于模拟 START_LOADING/START_UNLOADING 之后的装卸阶段推进。

## Prompt

当车辆已处于 LOADING 或 UNLOADING 状态且存在对应装卸作业时，执行本微技能：
1. 确认作业的 WorkUnits 等于该作业所处理货物 SizeUnits 之和（整数）。
2. 确认车辆类型的 HandlingRate：BIKE=1、VAN=2、MINI_TRUCK=3、TRUCK=4 工作单位/tick。
3. 在每个后续 Loading/Unloading Phase，将 WorkUnits 减去该车辆的 HandlingRate。
4. 若递减后 WorkUnits 达到 0 或以下，则在该 tick 末完成作业：装载完成时货物状态置为 ON_VEHICLE；卸载完成时按场景规定置为 DELIVERED，或在转运节点置为 PENDING_AT_ORIGIN。
5. 作业进行期间，车辆不得移动或开始其他作业。
仅推进装卸进度与完成判定，不处理移动、信号或路径决策。

## Objective

正确推进装卸作业进度并在完成时切换货物状态
## Applicable Signals

- 车辆已进入 LOADING 或 UNLOADING 状态
- 装卸作业已创建并具有 WorkUnits
- 进入 Loading/Unloading Phase

## Contraindications

- 车辆处于移动或其他非装卸状态
- 装卸作业尚未创建
- 需要处理移动、信号或路径决策的场景

## Intervention Moves

- 按货物 SizeUnits 之和确定作业 WorkUnits
- 按车辆类型确定 HandlingRate
- 每 tick 将 WorkUnits 减去 HandlingRate
- WorkUnits 归零或以下时在该 tick 末完成作业
- 装载完成置货物为 ON_VEHICLE
- 卸载完成置货物为 DELIVERED 或转运节点 PENDING_AT_ORIGIN

## Workflow Steps

- 确认车辆状态为 LOADING 或 UNLOADING 且作业存在
- 计算作业 WorkUnits 为相关货物 SizeUnits 之和
- 查表确定车辆 HandlingRate
- 在 Loading/Unloading Phase 将 WorkUnits 减去 HandlingRate
- 若 WorkUnits ≤ 0，则在该 tick 末完成作业并更新货物状态
- 作业进行期间保持车辆不可移动、不可开始其他作业

## Constraints

- WorkUnits 为整数，等于作业内货物 SizeUnits 之和
- HandlingRate 固定：BIKE=1、VAN=2、MINI_TRUCK=3、TRUCK=4
- 完成判定在 WorkUnits 达到 0 或以下的该 tick 末生效
- 作业进行中车辆不得移动或开始其他作业

## Cautions

- 卸载完成后的货物状态需依据是否为转运节点区分 DELIVERED 与 PENDING_AT_ORIGIN
- 递减发生在后续每个 Loading/Unloading Phase，而非开始作业的同一 tick

## Output Contract

- 作业 WorkUnits 递减至 0 或以下，货物状态更新为 ON_VEHICLE，或更新为 DELIVERED/PENDING_AT_ORIGIN（依场景与节点类型）。

## Example Therapist Responses

### Example 1

- Client/Input: VAN 在 tick t 开始装载，货物 SizeUnits 之和为 5，HandlingRate=2
- Therapist/Output: 后续每 tick WorkUnits 递减 2；当递减至 ≤0 的 tick 末，货物状态置为 ON_VEHICLE
- Notes: 作业进行期间车辆不可移动

## Triggers

- 车辆状态为 LOADING
- 车辆状态为 UNLOADING
- 需要计算某 tick 装卸作业剩余 WorkUnits
- 需要判定装卸作业是否在本 tick 完成

## Examples

### Example 1

Input:

  VAN 在 tick t 开始装载，货物 SizeUnits 之和为 5，HandlingRate=2

Output:

  后续每 tick WorkUnits 递减 2；当递减至 ≤0 的 tick 末，货物状态置为 ON_VEHICLE

Notes:

  作业进行期间车辆不可移动
