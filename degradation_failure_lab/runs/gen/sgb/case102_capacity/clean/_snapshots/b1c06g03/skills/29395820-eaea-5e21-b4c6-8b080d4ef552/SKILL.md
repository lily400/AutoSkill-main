---
id: "29395820-eaea-5e21-b4c6-8b080d4ef552"
name: "未交付货物迟到量结算规则"
description: "在仿真场景结束时，对仍未交付的货物按 (FinalTick + 1 - DueTime) 计算迟到量，用于最终评分结算。"
version: "0.1.0"
tags:
  - "仿真结算"
  - "计分规则"
  - "迟到量"
  - "未交付货物"
triggers:
  - "场景到达最终 tick 且存在未交付货物"
  - "需要计算迟到惩罚或服务评分"
---

# 未交付货物迟到量结算规则

在仿真场景结束时，对仍未交付的货物按 (FinalTick + 1 - DueTime) 计算迟到量，用于最终评分结算。

## Prompt

当仿真到达最终 tick 且存在未交付货物时，对每个未交付货物计算迟到量：lateness = (FinalTick + 1) - DueTime。逐条输出每个未交付货物的迟到量数值，供最终评分使用。若货物已在截止前交付或场景尚未结束，则不适用本规则。

## Objective

在场景结束时正确计算未交付货物的迟到量
## Applicable Signals

- 场景到达最终 tick 且存在未交付货物
- 需要计算迟到惩罚或服务评分

## Contraindications

- 货物已在截止前交付
- 场景尚未结束

## Intervention Moves

- 识别场景结束时仍未交付的货物
- 对每个未交付货物应用公式 lateness = (FinalTick + 1) - DueTime
- 输出每个未交付货物的迟到量数值

## Workflow Steps

- 确认场景已到达最终 tick
- 筛选出仍未交付的货物
- 对每个未交付货物计算 (FinalTick + 1) - DueTime
- 汇总并输出每个未交付货物的迟到量数值

## Constraints

- 仅在场景结束时应用
- 仅对未交付货物计算
- 公式必须为 (FinalTick + 1) - DueTime

## Cautions

- 场景未结束时不应提前结算
- 已交付货物不纳入迟到量计算

## Output Contract

- 每个未交付货物的迟到量数值列表

## Triggers

- 场景到达最终 tick 且存在未交付货物
- 需要计算迟到惩罚或服务评分
