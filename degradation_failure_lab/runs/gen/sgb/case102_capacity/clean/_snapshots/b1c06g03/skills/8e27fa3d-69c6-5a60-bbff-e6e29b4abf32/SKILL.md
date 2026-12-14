---
id: "8e27fa3d-69c6-5a60-bbff-e6e29b4abf32"
name: "信号相位通行门控校验"
description: "在车辆到达受信号控制的节点时，依据当前 tick 对应信号相位的 GreenEdges 集合判断该车辆所在入口边是否允许完成进入交叉口的移动；若入口边不在绿灯集合内，则阻止进入并将到达推迟到下一 tick。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号控制"
  - "通行判定"
  - "相位绿灯集合"
  - "微技能"
triggers:
  - "车辆 RemainingTravelTime 归零并尝试到达信号节点"
  - "需要判定某入口边在当前 tick 是否可通行"
examples:
  - input: "tick 4，V2 在 E2 上 RemainingTravelTime=1，t mod 6 = 4 对应 Phase C，GreenEdges={E18,E19,E7}"
    output: "E2 不在 GreenEdges 内，V2 不得在 tick 4 进入 N3，保持在下游边界并推迟到 tick 5"
    notes: "tick 5 仍为 Phase C，限制继续适用"
  - input: "tick 4，V3 在 E5 上 RemainingTravelTime=1，当前相位 GreenEdges 不含 E5"
    output: "V3 不得在 tick 4 进入 N3，到达推迟到 tick 5"
---

# 信号相位通行门控校验

在车辆到达受信号控制的节点时，依据当前 tick 对应信号相位的 GreenEdges 集合判断该车辆所在入口边是否允许完成进入交叉口的移动；若入口边不在绿灯集合内，则阻止进入并将到达推迟到下一 tick。

## Prompt

当车辆 RemainingTravelTime 归零并尝试到达信号节点时执行本微技能：
1. 确定当前 tick 对应的信号相位（例如按 t mod 周期长度映射到具体相位）。
2. 读取该相位的 GreenEdges 集合。
3. 检查车辆所在入口边是否属于 GreenEdges。
4. 若属于，允许车辆完成进入节点的移动。
5. 若不属于，禁止车辆进入节点，使其保持在下游边界，并将到达推迟到下一 tick；在后续 tick 重复本判定，直到入口边进入绿灯集合。
仅做单点通行判定，不承担整体 tick 处理流程。

## Objective

确保车辆仅在所属入口边处于当前相位绿灯集合时才完成节点进入
## Applicable Signals

- 车辆 RemainingTravelTime 归零并尝试到达信号节点
- 需要判定某入口边在当前 tick 是否可通行

## Contraindications

- 节点无信号控制
- 车辆尚未到达下游边界

## Intervention Moves

- 按 t mod 周期长度确定当前 tick 对应相位
- 读取该相位的 GreenEdges 集合
- 检查车辆入口边是否在 GreenEdges 内
- 在集合内则允许进入节点
- 不在集合内则阻止进入、保持下游边界并推迟到下一 tick

## Workflow Steps

- 确定当前 tick 对应的信号相位
- 读取该相位的 GreenEdges 集合
- 判断车辆所在入口边是否属于 GreenEdges
- 若属于则允许完成进入节点的移动
- 若不属于则禁止进入，保持车辆在下游边界并推迟到达至下一 tick
- 在后续 tick 重复判定直至入口边进入绿灯集合

## Constraints

- 仅在 Movement Execution Phase 内执行通行判定
- 判定必须基于当前 tick 对应相位的 GreenEdges 集合
- 入口边不在绿灯集合内时不得完成进入节点的移动

## Cautions

- 同一相位可能跨多个 tick 持续，需在每个 tick 重新判定
- 推迟到达的车辆应保持在下游边界而非回退

## Output Contract

- 车辆要么完成进入节点，要么保持在下游边界并推迟到下一 tick

## Example Therapist Responses

### Example 1

- Client/Input: tick 4，V2 在 E2 上 RemainingTravelTime=1，t mod 6 = 4 对应 Phase C，GreenEdges={E18,E19,E7}
- Therapist/Output: E2 不在 GreenEdges 内，V2 不得在 tick 4 进入 N3，保持在下游边界并推迟到 tick 5
- Notes: tick 5 仍为 Phase C，限制继续适用

### Example 2

- Client/Input: tick 4，V3 在 E5 上 RemainingTravelTime=1，当前相位 GreenEdges 不含 E5
- Therapist/Output: V3 不得在 tick 4 进入 N3，到达推迟到 tick 5

## Triggers

- 车辆 RemainingTravelTime 归零并尝试到达信号节点
- 需要判定某入口边在当前 tick 是否可通行

## Examples

### Example 1

Input:

  tick 4，V2 在 E2 上 RemainingTravelTime=1，t mod 6 = 4 对应 Phase C，GreenEdges={E18,E19,E7}

Output:

  E2 不在 GreenEdges 内，V2 不得在 tick 4 进入 N3，保持在下游边界并推迟到 tick 5

Notes:

  tick 5 仍为 Phase C，限制继续适用

### Example 2

Input:

  tick 4，V3 在 E5 上 RemainingTravelTime=1，当前相位 GreenEdges 不含 E5

Output:

  V3 不得在 tick 4 进入 N3，到达推迟到 tick 5
