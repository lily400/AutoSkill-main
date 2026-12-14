---
id: "f9e9f683-417b-5ccb-9d88-9730cf2bb77e"
name: "AFN 未送达货物延迟计算规则"
description: "在 AFN 物流仿真场景结束时，对仍未送达的货物按公式计算延迟值，用于服务评分中的延迟惩罚。当场景已结束且存在未送达货物、需要得出延迟惩罚数值时调用。"
version: "0.1.0"
tags:
  - "AFN"
  - "延迟计算"
  - "服务评分"
  - "场景评估"
triggers:
  - "场景结束时存在未送达货物"
  - "需要计算延迟惩罚以进行服务评分"
---

# AFN 未送达货物延迟计算规则

在 AFN 物流仿真场景结束时，对仍未送达的货物按公式计算延迟值，用于服务评分中的延迟惩罚。当场景已结束且存在未送达货物、需要得出延迟惩罚数值时调用。

## Prompt

确认场景已结束并取得 FinalTick 与每个未送达货物的 DueTime。对每个未送达货物计算延迟 = (FinalTick + 1 - DueTime)。仅对未送达货物计算，已送达货物不适用本规则。输出每个未送达货物的延迟数值，供服务评分使用。

## Objective

按公式计算未送达货物的延迟值
## Applicable Signals

- 场景已到达 FinalTick 且仍有未送达货物
- 评分流程需要延迟惩罚输入

## Contraindications

- 货物已在截止时间前送达
- 场景尚未结束

## Intervention Moves

- 读取 FinalTick 与货物 DueTime
- 对每个未送达货物套用公式 (FinalTick + 1 - DueTime)
- 汇总各未送达货物的延迟数值

## Workflow Steps

- 确认场景已结束并取得 FinalTick
- 识别所有未送达货物及其 DueTime
- 对每个未送达货物计算 (FinalTick + 1 - DueTime)
- 输出每个未送达货物的延迟数值

## Constraints

- 仅适用于未送达货物
- 仅在场景结束后计算
- 公式固定为 (FinalTick + 1 - DueTime)

## Cautions

- 已送达货物不适用本规则
- 场景未结束时不得提前计算

## Output Contract

- 每个未送达货物的延迟数值列表，可直接用于服务评分中的延迟惩罚计算。

## Triggers

- 场景结束时存在未送达货物
- 需要计算延迟惩罚以进行服务评分
