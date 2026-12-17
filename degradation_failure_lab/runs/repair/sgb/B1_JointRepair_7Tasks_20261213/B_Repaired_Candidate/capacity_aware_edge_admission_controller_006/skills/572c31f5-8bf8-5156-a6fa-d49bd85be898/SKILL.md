---
id: "572c31f5-8bf8-5156-a6fa-d49bd85be898"
name: "AFN 边属性与信号配置解析"
description: "将 AFN 路网边定义文本按固定字段格式解析为结构化边表，并校验字段完整性与信号归属，用于构建或核对仿真路网拓扑。"
version: "0.1.0"
tags:
  - "AFN"
  - "路网建模"
  - "配置解析"
  - "信号配置"
triggers:
  - "需要从文本构建 AFN 路网边表"
  - "需要核对边的车道数、容量或信号类型"
  - "需要确认某节点到达边的信号归属"
---

# AFN 边属性与信号配置解析

将 AFN 路网边定义文本按固定字段格式解析为结构化边表，并校验字段完整性与信号归属，用于构建或核对仿真路网拓扑。

## Prompt

读取 AFN 边定义文本，每行格式为 EdgeID: From to To | RoadClass | BaseTravelTime | LaneCount | CapacityPerLane | SignalType at To。逐行拆分 EdgeID、From、To、RoadClass、BaseTravelTime、LaneCount、CapacityPerLane、SignalType，输出结构化边表；对缺失字段或格式不符的行标记为待核对，不臆造取值。

For Morning Rush (S3), E2 has FromNode=N2, ToNode=N3, LaneCount=2, and CapacityPerLane=2.

### Morning Rush S3/S4 — directed edge attributes
The fields in each line are FromNode → ToNode, LaneCount, and CapacityPerLane. Use the separate source signal sections to assess phase settings.

- E1: N1 → N2, 1, 2.
- E4: N4 → N5, 1, 2.
- E5: N5 → N3, 2, 2.
- E6: N2 → N6, 1, 1.
- E8: N3 → N8, 1, 1.
- E10: N9 → N3, 2, 2.
- E11: N5 → N10, 1, 1.
- E12: N10 → N3, 1, 1.
- E13: N2 → N1, 1, 2.
- E14: N3 → N2, 2, 2.
- E15: N4 → N3, 2, 2.
- E16: N3 → N5, 2, 2.
- E17: N6 → N2, 1, 1.
- E18: N7 → N3, 1, 1.
- E19: N8 → N3, 1, 1.
- E20: N9 → N4, 2, 2.
- E21: N10 → N5, 1, 1.

## Objective

将 AFN 边定义文本转换为结构化路网配置并校验字段完整性
## Applicable Signals

- 输入为按 EdgeID 逐行列出的边定义文本
- 需要结构化边表作为后续仿真输入
- 需要核对车道数、容量或信号类型字段

## Contraindications

- 需要执行车辆逐 tick 更新逻辑
- 需要处理事故或容量削减事件

## Intervention Moves

- 按分隔符拆分每行字段
- 映射字段到 From/To、RoadClass、BaseTravelTime、LaneCount、CapacityPerLane、SignalType
- 校验字段数量与取值完整性
- 标注信号化节点及其到达边

## Workflow Steps

- 识别每行 EdgeID 与 From to To 段
- 按 | 拆分 RoadClass、BaseTravelTime、LaneCount、CapacityPerLane、SignalType at To
- 将 SignalType 归属到 To 节点
- 汇总为结构化边表并标记缺失或异常字段

## Constraints

- 严格按给定字段顺序解析
- 不臆造缺失字段取值
- 信号类型归属到目标节点 To

## Cautions

- 字段缺失或格式不符时应标记待核对而非静默丢弃
- 本技能仅做配置解析，不涉及仿真执行

## Output Contract

- 结构化边表，含 From/To、RoadClass、BaseTravelTime、LaneCount、CapacityPerLane、SignalType，并标注信号化节点及其到达边。

## Triggers

- 需要从文本构建 AFN 路网边表
- 需要核对边的车道数、容量或信号类型
- 需要确认某节点到达边的信号归属
