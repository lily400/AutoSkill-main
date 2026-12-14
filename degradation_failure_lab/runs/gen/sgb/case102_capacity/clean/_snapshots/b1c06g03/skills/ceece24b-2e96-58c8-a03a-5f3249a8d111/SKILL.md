---
id: "ceece24b-2e96-58c8-a03a-5f3249a8d111"
name: "进入边失败回退等待规则"
description: "当车辆请求 ENTER_EDGE 但未满足进入条件时，将其动作回退为在当前节点执行 WAIT，用于处理进入边失败的回退行为。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "车辆动作回退"
  - "ENTER_EDGE"
  - "WAIT"
triggers:
  - "车辆请求 ENTER_EDGE"
  - "进入条件校验失败"
---

# 进入边失败回退等待规则

当车辆请求 ENTER_EDGE 但未满足进入条件时，将其动作回退为在当前节点执行 WAIT，用于处理进入边失败的回退行为。

## Prompt

在每 tick 车辆动作执行阶段，若某车辆请求 ENTER_EDGE 但未通过进入条件校验，则不要放行该车辆进入下游边，而是将其动作改为在当前节点执行 WAIT，并据此更新车辆状态。

## Objective

在进入边条件不满足时回退为当前节点等待
## Applicable Signals

- 车辆请求 ENTER_EDGE
- 进入条件校验失败

## Contraindications

- 进入条件全部满足
- 车辆未请求进入边

## Intervention Moves

- 识别请求 ENTER_EDGE 的车辆
- 校验进入条件是否全部满足
- 条件不满足时将该车辆动作改为在当前节点 WAIT
- 更新车辆状态为当前节点 WAIT

## Workflow Steps

- 确认车辆本 tick 请求 ENTER_EDGE。
- 校验进入条件；若全部满足则按正常进入处理，不适用本规则。
- 若任一进入条件不满足，则取消进入动作，改为在当前节点执行 WAIT。
- 将车辆状态更新为在当前节点 WAIT。

## Constraints

- 仅在车辆请求 ENTER_EDGE 且进入条件校验失败时触发。
- 回退动作固定为在当前节点 WAIT，不得放行进入下游边。

## Cautions

- 进入条件全部满足时不应触发本回退规则。
- 车辆未请求进入边时不适用本规则。

## Output Contract

- 车辆状态更新为在当前节点 WAIT。

## Triggers

- 车辆请求 ENTER_EDGE
- 进入条件校验失败
