---
id: "8698044d-76aa-5ee8-a088-a4b9c48936f5"
name: "边容量准入校验"
description: "在离散时间步的移动执行阶段，对车辆发出的 ENTER_EDGE 请求做准入判定：同时校验目标边开放状态、最大容量（LaneCount × CapacityPerLane）以及下游节点信号/交叉口规则；任一条件不满足则将该请求回退为在当前节点 WAIT。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "车辆移动执行"
  - "容量校验"
  - "准入判定"
  - "AFN"
triggers:
  - "车辆在本 tick 请求 ENTER_EDGE"
  - "需要判断目标边是否可接纳新车辆"
  - "移动执行阶段需要处理进入请求的准入结果"
examples:
  - input: "车辆请求 ENTER_EDGE，目标边 Status = OPEN，进入后占用未超过 MaxVehicles，下游信号允许进入。"
    output: "允许进入。"
  - input: "车辆请求 ENTER_EDGE，但进入后占用将超过 MaxVehicles(edge)。"
    output: "该车辆在当前节点执行 WAIT。"
---

# 边容量准入校验

在离散时间步的移动执行阶段，对车辆发出的 ENTER_EDGE 请求做准入判定：同时校验目标边开放状态、最大容量（LaneCount × CapacityPerLane）以及下游节点信号/交叉口规则；任一条件不满足则将该请求回退为在当前节点 WAIT。

## Prompt

对每个 ENTER_EDGE 请求依次校验三项条件：(1) 目标边 Status = OPEN；(2) 允许进入后占用数不超过 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge)；(3) 下游节点的信号或交叉口规则允许进入。三项全部满足则判定允许进入；任一不满足则判定该车辆在当前节点执行 WAIT。逐请求给出明确结论，不修改其他规则或阶段。

## Objective

判定 ENTER_EDGE 请求是否可执行，并在失败时回退为 WAIT
## Applicable Signals

- 车辆在本 tick 请求 ENTER_EDGE
- 需要判断目标边是否可接纳新车辆

## Contraindications

- 非移动执行阶段
- 目标边状态未知或容量参数缺失

## Intervention Moves

- 读取目标边的 Status 并检查是否为 OPEN
- 计算 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 并检查进入后占用是否超限
- 检查下游节点的信号或交叉口规则是否允许进入
- 三项均满足则判定允许进入，否则判定为 WAIT

## Workflow Steps

- 对每个 ENTER_EDGE 请求，确认目标边 Status = OPEN。
- 计算 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge)，确认允许进入后占用不超过该上限。
- 确认下游节点的信号或交叉口规则允许进入。
- 三项条件全部满足则判定允许进入；任一不满足则判定该车辆在当前节点执行 WAIT。

## Constraints

- 三项条件必须同时满足才允许进入，缺一不可。
- 容量上限按 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge) 计算。
- 仅处理移动执行阶段的 ENTER_EDGE 请求，不扩展到其他阶段。

## Cautions

- 目标边状态未知或容量参数缺失时不应执行本判定。
- 失败请求统一回退为在当前节点 WAIT，而非其他动作。

## Output Contract

- 每个 ENTER_EDGE 请求得到允许进入或转为 WAIT 的明确结果。

## Example Therapist Responses

### Example 1

- Client/Input: 车辆请求 ENTER_EDGE，目标边 Status = OPEN，进入后占用未超过 MaxVehicles，下游信号允许进入。
- Therapist/Output: 允许进入。

### Example 2

- Client/Input: 车辆请求 ENTER_EDGE，但进入后占用将超过 MaxVehicles(edge)。
- Therapist/Output: 该车辆在当前节点执行 WAIT。

## Triggers

- 车辆在本 tick 请求 ENTER_EDGE
- 需要判断目标边是否可接纳新车辆
- 移动执行阶段需要处理进入请求的准入结果

## Examples

### Example 1

Input:

  车辆请求 ENTER_EDGE，目标边 Status = OPEN，进入后占用未超过 MaxVehicles，下游信号允许进入。

Output:

  允许进入。

### Example 2

Input:

  车辆请求 ENTER_EDGE，但进入后占用将超过 MaxVehicles(edge)。

Output:

  该车辆在当前节点执行 WAIT。
