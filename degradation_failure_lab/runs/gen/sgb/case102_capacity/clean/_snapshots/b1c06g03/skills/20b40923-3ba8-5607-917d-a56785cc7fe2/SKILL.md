---
id: "20b40923-3ba8-5607-917d-a56785cc7fe2"
name: "信号相位到达门控规则"
description: "在车辆到达受信号控制节点时，依据当前 tick 对应的信号相位 GreenEdges 判定是否允许完成进入交叉口的移动；若所在边不在绿灯集合内则推迟到达。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号控制"
  - "到达判定"
  - "相位门控"
triggers:
  - "车辆 RemainingTravelTime 归零并尝试到达受信号控制的节点"
  - "需要判断某条边在当前 tick 是否允许通行"
examples:
  - input: "tick 4，V2 在 E2 上 RemainingTravelTime=1，V3 在 E5 上 RemainingTravelTime=1，两边的开放且不拥堵；tick 4 对应 Phase C，GreenEdges={E18,E19,E7}"
    output: "V2 与 V3 的剩余时间递减至 0 并尝试到达 N3，但 Phase C 不含 E2 或 E5，故均不得完成进入交叉口的移动，到达推迟到 tick 5，车辆保持在各自边的下游边界"
    notes: "tick 5 仍为 Phase C，限制继续适用"
---

# 信号相位到达门控规则

在车辆到达受信号控制节点时，依据当前 tick 对应的信号相位 GreenEdges 判定是否允许完成进入交叉口的移动；若所在边不在绿灯集合内则推迟到达。

## Prompt

当车辆 RemainingTravelTime 归零并尝试到达受信号控制的节点时，先确定当前 tick 对应的信号相位及其 GreenEdges 集合，再判断车辆所在边是否在绿灯集合内：在则允许完成进入节点的移动；不在则禁止进入，将到达推迟到后续 tick，车辆保持在其边的下游边界。

## Objective

确保车辆仅在所属边处于当前相位绿灯集合时才完成节点进入，否则推迟到后续 tick。
## Applicable Signals

- 车辆 RemainingTravelTime 归零并尝试到达受信号控制的节点
- 需要判断某条边在当前 tick 是否允许通行

## Contraindications

- 节点无信号控制
- 边处于关闭或拥堵状态需先按其他规则处理

## Intervention Moves

- 确定当前 tick 对应的信号相位
- 读取该相位的 GreenEdges 集合
- 判断车辆所在边是否在 GreenEdges 内
- 在绿灯集合内则允许完成进入节点的移动
- 不在绿灯集合内则禁止进入并将到达推迟到后续 tick

## Workflow Steps

- 在 Movement Execution Phase 中，车辆 RemainingTravelTime 递减至 0 并尝试到达节点
- 计算当前 tick 对应的信号相位，取得其 GreenEdges 集合
- 若车辆所在边属于 GreenEdges，则允许完成进入节点的移动
- 若车辆所在边不属于 GreenEdges，则禁止进入，将到达推迟到后续 tick，车辆保持在其边的下游边界

## Constraints

- 仅当车辆所在边处于当前相位 GreenEdges 集合内时才允许完成节点进入
- 边不在绿灯集合内时不得完成进入交叉口的移动

## Cautions

- 推迟到达后，后续 tick 若仍处于同一相位且边仍不在 GreenEdges 内，则继续禁止进入

## Output Contract

- 到达被允许或明确推迟到下一 tick 的判定结果

## Example Therapist Responses

### Example 1

- Client/Input: tick 4，V2 在 E2 上 RemainingTravelTime=1，V3 在 E5 上 RemainingTravelTime=1，两边的开放且不拥堵；tick 4 对应 Phase C，GreenEdges={E18,E19,E7}
- Therapist/Output: V2 与 V3 的剩余时间递减至 0 并尝试到达 N3，但 Phase C 不含 E2 或 E5，故均不得完成进入交叉口的移动，到达推迟到 tick 5，车辆保持在各自边的下游边界
- Notes: tick 5 仍为 Phase C，限制继续适用

## Triggers

- 车辆 RemainingTravelTime 归零并尝试到达受信号控制的节点
- 需要判断某条边在当前 tick 是否允许通行

## Examples

### Example 1

Input:

  tick 4，V2 在 E2 上 RemainingTravelTime=1，V3 在 E5 上 RemainingTravelTime=1，两边的开放且不拥堵；tick 4 对应 Phase C，GreenEdges={E18,E19,E7}

Output:

  V2 与 V3 的剩余时间递减至 0 并尝试到达 N3，但 Phase C 不含 E2 或 E5，故均不得完成进入交叉口的移动，到达推迟到 tick 5，车辆保持在各自边的下游边界

Notes:

  tick 5 仍为 Phase C，限制继续适用
