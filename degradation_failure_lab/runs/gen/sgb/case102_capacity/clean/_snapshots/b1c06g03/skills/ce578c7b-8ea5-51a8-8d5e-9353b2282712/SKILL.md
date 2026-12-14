---
id: "ce578c7b-8ea5-51a8-8d5e-9353b2282712"
name: "车辆装卸速率与作业互斥约束参考"
description: "提供各车辆类型 HandlingRate 常量取值，以及作业进行中车辆不可移动、不可开启新作业的互斥约束说明。用于查询速率参数与作业互斥边界，不执行作业推进或创建逻辑。"
version: "0.1.0"
tags:
  - "AFN"
  - "装卸速率"
  - "作业互斥"
  - "规则参考"
triggers:
  - "需要确认某车辆类型的 HandlingRate"
  - "需要判断作业进行中车辆是否可移动或开启新作业"
examples:
  - input: "VAN 的 HandlingRate 是多少？"
    output: "VAN 的 HandlingRate 为 2 work units per tick。"
  - input: "车辆正在装卸作业时能否移动或开始新作业？"
    output: "不能。作业进行中车辆不可移动，也不可开启新作业。"
---

# 车辆装卸速率与作业互斥约束参考

提供各车辆类型 HandlingRate 常量取值，以及作业进行中车辆不可移动、不可开启新作业的互斥约束说明。用于查询速率参数与作业互斥边界，不执行作业推进或创建逻辑。

## Prompt

当需要确认某车辆类型的装卸速率常量，或需要判断作业进行中车辆是否可移动、是否可开启新作业时，使用本参考。按车辆类型返回对应 HandlingRate 值，并说明作业进行中的互斥约束。仅作参数与约束查询，不执行作业推进、创建或完成逻辑。

## Objective

提供装卸速率常量与作业互斥约束的查询依据
## Applicable Signals

- 查询某车辆类型的装卸速率
- 判断作业进行中车辆的行动边界

## Contraindications

- 需要执行具体作业推进或创建逻辑时不应使用本参考

## Intervention Moves

- 按车辆类型返回 HandlingRate 常量
- 说明作业进行中的互斥约束

## Workflow Steps

- 识别查询对象：车辆类型速率或作业互斥约束
- 若查询速率，按车辆类型返回对应 HandlingRate 值
- 若查询互斥约束，说明作业进行中车辆不可移动且不可开启新作业

## Constraints

- 仅提供静态参数与约束参考，不执行作业推进或创建动作
- 速率取值须与车辆类型一一对应

## Cautions

- 本参考不覆盖作业创建、推进与完成的执行逻辑，相关需求应转交执行类技能

## Output Contract

- 返回对应车辆类型的 HandlingRate 速率值，或返回作业进行中车辆不可移动/不可开启新作业的互斥约束说明。

## Example Therapist Responses

### Example 1

- Client/Input: VAN 的 HandlingRate 是多少？
- Therapist/Output: VAN 的 HandlingRate 为 2 work units per tick。

### Example 2

- Client/Input: 车辆正在装卸作业时能否移动或开始新作业？
- Therapist/Output: 不能。作业进行中车辆不可移动，也不可开启新作业。

## Triggers

- 需要确认某车辆类型的 HandlingRate
- 需要判断作业进行中车辆是否可移动或开启新作业

## Examples

### Example 1

Input:

  VAN 的 HandlingRate 是多少？

Output:

  VAN 的 HandlingRate 为 2 work units per tick。

### Example 2

Input:

  车辆正在装卸作业时能否移动或开始新作业？

Output:

  不能。作业进行中车辆不可移动，也不可开启新作业。
