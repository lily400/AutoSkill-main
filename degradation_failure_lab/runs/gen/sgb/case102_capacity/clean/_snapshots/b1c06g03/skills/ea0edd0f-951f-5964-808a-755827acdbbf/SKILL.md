---
id: "ea0edd0f-951f-5964-808a-755827acdbbf"
name: "装卸作业创建与状态锁定规则"
description: "当车辆在合法动作阶段选择 START_LOADING 或 START_UNLOADING 时，依据相关货物汇总总 WorkUnits 创建作业，并将车辆状态切换为 LOADING/UNLOADING；作业进行期间锁定车辆，禁止移动或开启新作业。"
version: "0.1.0"
tags:
  - "AFN"
  - "装卸作业"
  - "WorkUnits"
  - "状态锁定"
  - "离散时间步"
triggers:
  - "车辆在合法动作阶段选择 START_LOADING"
  - "车辆在合法动作阶段选择 START_UNLOADING"
  - "需要为相关货物创建作业并计算总 WorkUnits"
---

# 装卸作业创建与状态锁定规则

当车辆在合法动作阶段选择 START_LOADING 或 START_UNLOADING 时，依据相关货物汇总总 WorkUnits 创建作业，并将车辆状态切换为 LOADING/UNLOADING；作业进行期间锁定车辆，禁止移动或开启新作业。

## Prompt

在车辆选择 START_LOADING 或 START_UNLOADING 的 tick 上执行：1) 确认车辆当前无进行中的作业且状态允许装卸；2) 收集该作业涉及的货物清单；3) 汇总这些货物的 SizeUnits 得到整数总 WorkUnits；4) 创建作业记录（货物清单 + 总 WorkUnits）；5) 将车辆状态置为 LOADING 或 UNLOADING。作业进行期间保持车辆锁定，不得移动或启动新作业。工作量递减与完成判定不在本技能范围内。

## Objective

在启动装卸时正确建立作业并锁定车辆状态
## Applicable Signals

- 车辆在合法动作阶段选择 START_LOADING 或 START_UNLOADING
- 需要为相关货物创建作业并计算总 WorkUnits

## Contraindications

- 车辆已有进行中的作业
- 车辆状态不允许装卸

## Intervention Moves

- 校验车辆无进行中作业且状态允许装卸
- 收集作业涉及的货物清单
- 汇总货物 SizeUnits 得到整数总 WorkUnits
- 创建作业记录并写入货物清单与总 WorkUnits
- 将车辆状态置为 LOADING 或 UNLOADING
- 作业进行期间锁定车辆，禁止移动或启动新作业

## Workflow Steps

- 确认车辆当前无进行中的作业且状态允许装卸
- 收集该作业涉及的货物清单
- 汇总货物 SizeUnits 得到整数总 WorkUnits
- 创建作业记录（货物清单 + 总 WorkUnits）
- 将车辆状态置为 LOADING 或 UNLOADING
- 作业进行期间保持车辆锁定，禁止移动或启动新作业

## Constraints

- 总 WorkUnits 必须为整数，等于作业涉及货物 SizeUnits 之和
- 作业进行期间车辆不得移动或启动新作业
- 工作量递减与完成判定由后续阶段处理，不在本技能内执行

## Cautions

- 若车辆已有进行中作业或状态不允许装卸，不得启动新作业

## Output Contract

- 新建作业记录（含货物清单与总 WorkUnits）及车辆状态置为 LOADING/UNLOADING，且车辆在作业期间保持锁定。

## Triggers

- 车辆在合法动作阶段选择 START_LOADING
- 车辆在合法动作阶段选择 START_UNLOADING
- 需要为相关货物创建作业并计算总 WorkUnits
