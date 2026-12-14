---
id: "a4c722c7-2c0c-5cff-b7b2-fb2ac3560ad6"
name: "AFN 离散时间步仿真规则参考"
description: "提供 AFN（Arclight Freight Network）物流仿真中离散 tick 时间模型与基本运行约定的参考知识，用于理解或校验仿真主循环的时间推进逻辑。"
version: "0.1.0"
tags:
  - "AFN"
  - "离散时间步"
  - "tick"
  - "仿真规则"
  - "参考"
triggers:
  - "需要确认 AFN 仿真中 tick 的定义与索引方式"
  - "实现或校验仿真主循环的时间推进逻辑"
---

# AFN 离散时间步仿真规则参考

提供 AFN（Arclight Freight Network）物流仿真中离散 tick 时间模型与基本运行约定的参考知识，用于理解或校验仿真主循环的时间推进逻辑。

## Prompt

当需要确认 AFN 仿真的时间模型时，引用本参考：仿真时间离散，每一步称为一个 tick，tick 以非负整数 t = 0, 1, 2, ... 索引。据此说明或校验仿真主循环如何按 tick 推进。本参考仅覆盖时间模型与基本运行约定，不提供节点/边容量、信号配时等细节。

## Objective

为 AFN 仿真提供离散时间步与基本运行规则的可查参考。
## Applicable Signals

- 调用方需要明确仿真时间如何离散化与索引
- 调用方在编写或审查仿真主循环的时间推进部分

## Contraindications

- 需要具体节点/边容量或信号配时细节时（本片段未覆盖）

## Intervention Moves

- 说明 tick 为离散步并以非负整数索引
- 将时间模型对应到仿真主循环的推进方式

## Workflow Steps

- 确认调用方关注的是仿真时间模型而非容量或信号细节
- 说明时间离散、每步为一个 tick、以非负整数 t = 0, 1, 2, ... 索引
- 据此指导或校验仿真主循环按 tick 推进

## Constraints

- 仅覆盖时间模型与基本运行约定，不扩展到未覆盖的容量、信号、车辆等细节

## Cautions

- 若调用方需要容量或信号配时等细节，应转向其他覆盖相应内容的资产

## Output Contract

- 明确 tick 为非负整数离散步的仿真时间模型说明。

## Triggers

- 需要确认 AFN 仿真中 tick 的定义与索引方式
- 实现或校验仿真主循环的时间推进逻辑
