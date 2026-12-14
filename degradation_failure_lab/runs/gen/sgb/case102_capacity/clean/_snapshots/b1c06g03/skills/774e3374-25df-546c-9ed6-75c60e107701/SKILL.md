---
id: "774e3374-25df-546c-9ed6-75c60e107701"
name: "AFN 每 tick 合法动作选择规则"
description: "规定 AFN 仿真中每个非离线车辆在每个 tick 只能从固定动作集中选择一个动作，且该动作在容量与冲突校验前仅视为请求。用于确定某车辆当前 tick 的可执行动作，或实现、校验动作合法性。"
version: "0.1.0"
tags:
  - "AFN"
  - "交通仿真"
  - "车辆动作"
  - "单步决策"
  - "规则约束"
triggers:
  - "需要确定某车辆在当前 tick 可执行的动作"
  - "实现或校验 AFN 车辆动作合法性"
  - "需要枚举单步动作集合并选定唯一动作"
  - "需要定义车辆每 tick 可选动作"
  - "校验仿真动作是否合法"
  - "实现车辆单步决策逻辑"
examples:
  - input: "车辆在节点，需进入某出边"
    output: "ENTER_EDGE(edgeID)，标记为待校验请求"
    notes: "需车辆当前在节点"
  - input: "车辆已在边上且无其他动作"
    output: "CONTINUE_TRAVEL"
    notes: "隐式动作"
---

# AFN 每 tick 合法动作选择规则

规定 AFN 仿真中每个非离线车辆在每个 tick 只能从固定动作集中选择一个动作，且该动作在容量与冲突校验前仅视为请求。用于确定某车辆当前 tick 的可执行动作，或实现、校验动作合法性。

## Prompt

针对给定车辆与当前 tick，先确认车辆状态为非离线；若为 OFFLINE 则不适用本规则。然后从固定动作集中为该车辆选择且仅选择一个动作：WAIT、ENTER_EDGE(edgeID)、CONTINUE_TRAVEL、START_LOADING(consignmentIDs)、START_UNLOADING(consignmentIDs)、GO_OFFLINE、GO_ONLINE。按动作前提校验：ENTER_EDGE 需车辆当前在节点；CONTINUE_TRAVEL 适用于已在边上（无其他动作时隐式生效）；START_UNLOADING 的货物须在车上且目的地或允许换装节点匹配当前节点；GO_OFFLINE 需在 HomeDepot；GO_ONLINE 需已在 HomeDepot 且当前为 OFFLINE。输出该车辆本 tick 的唯一动作请求，并注明其仍需经容量与冲突校验阶段验证。

## Objective

约束每个 tick 内车辆动作的合法集合与请求语义
## Applicable Signals

- 车辆状态为非离线
- 处于单个 tick 的动作决策点
- 需要校验动作是否属于合法动作集
- 需要枚举车辆可选动作
- 需要判断某动作是否属于合法集合
- 需要确认单 tick 单动作约束

## Contraindications

- 需要跨阶段调度或全局控制策略
- 车辆已处于 OFFLINE 状态
- 需要容量与冲突校验或交付判定结果
- 需要处理容量与冲突校验阶段
- 需要定义信号灯配时

## Intervention Moves

- 确认车辆非离线状态
- 从固定动作集中选择唯一动作
- 按动作前提校验合法性
- 将动作标记为待校验请求
- 确认车辆状态为非离线
- 从固定动作集合中选择恰好一个动作
- 按动作前提校验适用性
- 标注该动作为待校验请求

## Workflow Steps

- 确认车辆当前状态为非离线。
- 从动作集中选择且仅选择一个动作：WAIT、ENTER_EDGE、CONTINUE_TRAVEL、START_LOADING、START_UNLOADING、GO_OFFLINE、GO_ONLINE。
- 校验动作前提：ENTER_EDGE 需在节点；CONTINUE_TRAVEL 需在边上；START_UNLOADING 需货物在车上且目的地或允许换装节点匹配当前节点；GO_OFFLINE 需在 HomeDepot；GO_ONLINE 需在 HomeDepot 且当前为 OFFLINE。
- 输出该车辆本 tick 的唯一动作请求，并注明其仍需经容量与冲突校验阶段验证。
- 确认目标车辆当前状态为非离线。
- 从合法动作集合中选择恰好一个动作：WAIT、ENTER_EDGE(edgeID)、CONTINUE_TRAVEL、START_LOADING(consignmentIDs)、START_UNLOADING(consignmentIDs)、GO_OFFLINE、GO_ONLINE。
- 按动作前提校验适用性：ENTER_EDGE 需当前在节点；CONTINUE_TRAVEL 需已在边上；GO_OFFLINE 需在 HomeDepot；GO_ONLINE 需在 HomeDepot 且当前为 OFFLINE。
- 将所选动作标记为请求，等待容量与冲突校验阶段确认。

## Constraints

- 每个非离线车辆每 tick 只能选择一个动作
- 动作在校验前仅为请求，不保证被执行
- GO_ONLINE 仅适用于当前为 OFFLINE 且已在 HomeDepot 的车辆
- GO_OFFLINE 与 GO_ONLINE 仅在 HomeDepot 有效

## Cautions

- CONTINUE_TRAVEL 在无其他动作可用时为隐式动作
- 动作合法性不等于动作被执行，需等待容量与冲突校验
- 本规则不覆盖容量与冲突校验结果
- 本规则不涉及信号灯配时

## Output Contract

- 输出该车辆本 tick 的唯一合法动作请求，并标注其待容量与冲突校验阶段验证。
- 一份可枚举的合法动作清单及单动作约束说明

## Example Therapist Responses

### Example 1

- Client/Input: 车辆在节点，需进入某出边
- Therapist/Output: ENTER_EDGE(edgeID)，标记为待校验请求
- Notes: 需车辆当前在节点

### Example 2

- Client/Input: 车辆已在边上且无其他动作
- Therapist/Output: CONTINUE_TRAVEL
- Notes: 隐式动作

## Triggers

- 需要确定某车辆在当前 tick 可执行的动作
- 实现或校验 AFN 车辆动作合法性
- 需要枚举单步动作集合并选定唯一动作
- 需要定义车辆每 tick 可选动作
- 校验仿真动作是否合法
- 实现车辆单步决策逻辑

## Examples

### Example 1

Input:

  车辆在节点，需进入某出边

Output:

  ENTER_EDGE(edgeID)，标记为待校验请求

Notes:

  需车辆当前在节点

### Example 2

Input:

  车辆已在边上且无其他动作

Output:

  CONTINUE_TRAVEL

Notes:

  隐式动作
