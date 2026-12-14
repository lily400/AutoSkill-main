---
id: "116340cc-2082-5dd3-8133-6a2b21c433da"
name: "装卸期间车辆锁定规则"
description: "当车辆存在进行中的装卸作业（状态为 LOADING 或 UNLOADING）时，禁止其移动或启动新作业；用于生成或校验某车辆本 tick 合法动作集合时，过滤掉移动与新作业动作。"
version: "0.1.0"
tags:
  - "动作合法性"
  - "状态互斥"
  - "装卸作业"
  - "AFN"
triggers:
  - "为某车辆生成或校验本 tick 合法动作集合"
  - "车辆状态为 LOADING 或 UNLOADING"
examples:
  - input: "车辆状态为 LOADING，存在进行中作业，待校验合法动作集合包含 MOVE 与 START_UNLOADING"
    output: "合法动作集合中移除 MOVE 与 START_UNLOADING，仅保留作业推进处理"
    notes: "作业进行中车辆被锁定"
---

# 装卸期间车辆锁定规则

当车辆存在进行中的装卸作业（状态为 LOADING 或 UNLOADING）时，禁止其移动或启动新作业；用于生成或校验某车辆本 tick 合法动作集合时，过滤掉移动与新作业动作。

## Prompt

在判定某车辆本 tick 合法动作集合时，先检查该车辆是否处于 LOADING 或 UNLOADING 状态（即存在进行中的装卸作业）。若存在进行中作业，则从合法动作集合中移除所有移动动作与启动新作业动作，仅保留作业推进（按 HandlingRate 递减 WorkUnits）相关处理；若不存在进行中作业，则不应用本规则。

## Objective

防止装卸作业进行中的车辆执行移动或新作业动作
## Applicable Signals

- 车辆状态为 LOADING
- 车辆状态为 UNLOADING
- 车辆存在进行中的装卸作业

## Contraindications

- 车辆无进行中作业
- 车辆处于空闲或移动状态

## Intervention Moves

- 检查车辆当前状态是否为 LOADING 或 UNLOADING
- 若存在进行中作业，从合法动作集合中移除移动动作
- 若存在进行中作业，从合法动作集合中移除启动新作业动作
- 保留作业推进处理，不中断进行中作业

## Workflow Steps

- 读取车辆当前状态
- 判断状态是否为 LOADING 或 UNLOADING
- 若为是，过滤合法动作集合，剔除移动与启动新作业动作
- 若为否，不应用本规则，返回原合法动作集合

## Constraints

- 进行中作业期间车辆不得移动
- 进行中作业期间车辆不得启动另一作业
- 作业推进按 HandlingRate 递减 WorkUnits，不受本规则阻断

## Cautions

- 仅约束动作合法性，不负责 WorkUnits 递减计算
- 作业完成判定在 WorkUnits 归零的当 tick 结束时发生，完成前仍受锁定约束

## Output Contract

- 被过滤后的合法动作集合，不含移动或新作业动作

## Example Therapist Responses

### Example 1

- Client/Input: 车辆状态为 LOADING，存在进行中作业，待校验合法动作集合包含 MOVE 与 START_UNLOADING
- Therapist/Output: 合法动作集合中移除 MOVE 与 START_UNLOADING，仅保留作业推进处理
- Notes: 作业进行中车辆被锁定

## Triggers

- 为某车辆生成或校验本 tick 合法动作集合
- 车辆状态为 LOADING 或 UNLOADING

## Examples

### Example 1

Input:

  车辆状态为 LOADING，存在进行中作业，待校验合法动作集合包含 MOVE 与 START_UNLOADING

Output:

  合法动作集合中移除 MOVE 与 START_UNLOADING，仅保留作业推进处理

Notes:

  作业进行中车辆被锁定
