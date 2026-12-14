---
id: "08f93242-4678-5d93-8d82-4501a5f656d2"
name: "未交付货物延迟计分规则"
description: "在仿真场景收尾结算阶段，对场景结束时仍未交付的货物按 (FinalTick + 1 - DueTime) 计算延迟量，用于最终评分。"
version: "0.1.0"
tags:
  - "AFN"
  - "结算"
  - "延迟计分"
  - "未交付货物"
  - "评分"
triggers:
  - "场景到达 FinalTick 且存在未交付货物"
  - "需要计算最终 Network Service Score"
  - "仿真收尾结算阶段需要确定未交付货物的延迟罚分"
---

# 未交付货物延迟计分规则

在仿真场景收尾结算阶段，对场景结束时仍未交付的货物按 (FinalTick + 1 - DueTime) 计算延迟量，用于最终评分。

## Prompt

当场景到达 FinalTick 且存在未交付货物时，对每个未交付货物计算延迟量：lateness = (FinalTick + 1) - DueTime。仅对场景结束时仍未交付的货物应用此公式；已按时交付的货物不计算延迟。将每个未交付货物的延迟量作为结算结果输出，供最终 Network Service Score 计算使用。

## Objective

在场景结束时正确计算未交付货物的延迟罚分
## Applicable Signals

- 场景已到达 FinalTick
- 存在未交付货物
- 需要计算最终 Network Service Score

## Contraindications

- 货物已在 DueTime 前交付
- 场景尚未结束（未到达 FinalTick）

## Intervention Moves

- 识别场景结束时仍未交付的货物
- 对每个未交付货物应用公式 lateness = (FinalTick + 1) - DueTime
- 输出每个未交付货物的延迟量数值

## Workflow Steps

- 确认场景已到达 FinalTick
- 筛选出场景结束时仍未交付的货物
- 对每个未交付货物计算 lateness = (FinalTick + 1) - DueTime
- 汇总各未交付货物的延迟量用于最终评分

## Constraints

- 仅对场景结束时仍未交付的货物应用此公式
- 公式固定为 (FinalTick + 1) - DueTime，不得更改

## Cautions

- 已按时交付的货物不参与此延迟计算
- 场景未结束时不应提前结算

## Output Contract

- 每个未交付货物的延迟量数值，可用于最终 Network Service Score 计算

## Triggers

- 场景到达 FinalTick 且存在未交付货物
- 需要计算最终 Network Service Score
- 仿真收尾结算阶段需要确定未交付货物的延迟罚分
