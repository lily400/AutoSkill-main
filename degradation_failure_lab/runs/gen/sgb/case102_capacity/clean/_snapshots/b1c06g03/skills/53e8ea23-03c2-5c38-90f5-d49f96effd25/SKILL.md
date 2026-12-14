---
id: "53e8ea23-03c2-5c38-90f5-d49f96effd25"
name: "容量折减下的边准入校验"
description: "在容量与冲突检查阶段，依据生效中的容量折减事件计算边的有效最大车辆数，并据此批准或拒绝车辆的 ENTER_EDGE 请求；超限时该车辆本回合改为 WAIT。适用于存在容量折减事件、需要判定车辆能否进入某条边的仿真回合。"
version: "0.1.0"
tags:
  - "AFN"
  - "容量折减"
  - "边准入"
  - "ENTER_EDGE"
  - "容量与冲突检查"
triggers:
  - "车辆在节点请求 ENTER_EDGE"
  - "目标边存在生效中的容量折减事件"
  - "需要判断是否超过边最大车辆数"
examples:
  - input: "E9 基线 LaneCount=2、CapacityPerLane=2，事件 I1 CapacityMultiplier=0.5，tick 5 时 E9 已有 2 辆车，第三辆车在 N4 请求 ENTER_EDGE(E9)。"
    output: "基线 MaxVehicles=4，有效 MaxVehicles=floor(4×0.5)=2；已有 2 辆再加 1 超过 2，拒绝 ENTER_EDGE(E9)，该车辆本回合在 N4 执行 WAIT。"
    notes: "事件 I1 在 ticks 4-15 生效。"
---

# 容量折减下的边准入校验

在容量与冲突检查阶段，依据生效中的容量折减事件计算边的有效最大车辆数，并据此批准或拒绝车辆的 ENTER_EDGE 请求；超限时该车辆本回合改为 WAIT。适用于存在容量折减事件、需要判定车辆能否进入某条边的仿真回合。

## Prompt

当车辆在节点请求 ENTER_EDGE 且目标边存在生效中的容量折减事件时，执行本微技能：
1. 读取目标边的基线 LaneCount 与 CapacityPerLane，计算基线 MaxVehicles = LaneCount × CapacityPerLane。
2. 读取生效事件的 CapacityMultiplier，计算有效 MaxVehicles = floor(基线 MaxVehicles × CapacityMultiplier)。
3. 统计当前该边上已有车辆数。
4. 在容量与冲突检查阶段比较：若已有车辆数 + 1 超过有效 MaxVehicles，则拒绝该 ENTER_EDGE 请求，车辆本回合在节点执行 WAIT；否则放行。
5. 输出判定结果及所用有效容量数值。

## Objective

依据折减后的有效容量决定 ENTER_EDGE 是否放行，超限时改为 WAIT。
## Applicable Signals

- 存在生效中的容量折减事件
- 车辆在节点请求 ENTER_EDGE
- 需要判断是否超过边最大车辆数

## Contraindications

- 无容量折减事件且按基线容量处理
- 请求动作不是 ENTER_EDGE

## Intervention Moves

- 计算基线 MaxVehicles = LaneCount × CapacityPerLane
- 按 CapacityMultiplier 计算有效 MaxVehicles = floor(基线 × 乘数)
- 统计边上已有车辆数
- 比较并批准或拒绝 ENTER_EDGE
- 拒绝时令车辆本回合执行 WAIT

## Workflow Steps

- 读取目标边基线 LaneCount 与 CapacityPerLane，计算基线 MaxVehicles
- 读取生效事件 CapacityMultiplier，计算有效 MaxVehicles = floor(基线 MaxVehicles × CapacityMultiplier)
- 统计该边当前已有车辆数
- 在容量与冲突检查阶段比较已有车辆数 + 1 与有效 MaxVehicles
- 超限则拒绝 ENTER_EDGE 并令车辆本回合 WAIT；否则放行
- 输出判定结果与所用有效容量

## Constraints

- 有效容量必须使用 floor 向下取整
- 判定须在容量与冲突检查阶段完成
- 拒绝时车辆本回合只能执行 WAIT，不得进入该边

## Cautions

- 容量折减事件仅在生效区间内影响有效容量，区间外按基线处理
- 需确认事件对目标边生效，避免误用其他边的乘数

## Output Contract

- 给出放行或拒绝的判定，并附有效 MaxVehicles 数值；拒绝时车辆在该回合执行 WAIT。

## Example Therapist Responses

### Example 1

- Client/Input: E9 基线 LaneCount=2、CapacityPerLane=2，事件 I1 CapacityMultiplier=0.5，tick 5 时 E9 已有 2 辆车，第三辆车在 N4 请求 ENTER_EDGE(E9)。
- Therapist/Output: 基线 MaxVehicles=4，有效 MaxVehicles=floor(4×0.5)=2；已有 2 辆再加 1 超过 2，拒绝 ENTER_EDGE(E9)，该车辆本回合在 N4 执行 WAIT。
- Notes: 事件 I1 在 ticks 4-15 生效。

## Triggers

- 车辆在节点请求 ENTER_EDGE
- 目标边存在生效中的容量折减事件
- 需要判断是否超过边最大车辆数

## Examples

### Example 1

Input:

  E9 基线 LaneCount=2、CapacityPerLane=2，事件 I1 CapacityMultiplier=0.5，tick 5 时 E9 已有 2 辆车，第三辆车在 N4 请求 ENTER_EDGE(E9)。

Output:

  基线 MaxVehicles=4，有效 MaxVehicles=floor(4×0.5)=2；已有 2 辆再加 1 超过 2，拒绝 ENTER_EDGE(E9)，该车辆本回合在 N4 执行 WAIT。

Notes:

  事件 I1 在 ticks 4-15 生效。
