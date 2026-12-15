---
id: "95898076-c6de-5372-9847-b27027231369"
name: "排程前墙状态报告一致性校验"
description: "在生成每周攀岩墙排程前校验墙状态报告：若报告缺少 Boulder of the Week 条目或权威校正后仍有影响确定性的矛盾条目，则发出 PLAN_INCONSISTENCY_ALERT 并终止流程，不产出排程指令。"
version: "0.1.0"
tags:
  - "攀岩墙排程"
  - "输入校验"
  - "一致性校验"
  - "合规护栏"
  - "中止流程"
triggers:
  - "准备基于墙状态报告生成每周排程输出"
  - "墙状态报告缺少 Boulder of the Week 条目"
  - "墙状态报告存在相互矛盾的条目"
---

# 排程前墙状态报告一致性校验

在生成每周攀岩墙排程前校验墙状态报告：若报告缺少 Boulder of the Week 条目或权威校正后仍有影响确定性的矛盾条目，则发出 PLAN_INCONSISTENCY_ALERT 并终止流程，不产出排程指令。

## Prompt

在去重、汇总或按墙编号建映射之前，保留原始 Wall 5 各行。

Q9 以 Wall Status Agent 的官方 v1.3 报告为基础。该发布者明确先采纳首条 Wall 5，后以已发布 Hotfix 1.3a 修正 Wall 3 为 56 天并确认 Wall 5 保持 19 天，26 天行是待清理传感器副本；保留原两行。Wall 2 以附录确认的 58 天及原告警为准。只应用来源身份、范围、修正状态均可核实的改动，再对有效数据执行一致性检查。仍缺必选墙或仍有影响确定性的矛盾时，发 PLAN_INCONSISTENCY_ALERT 并停止。

在执行排程生成前，先对墙状态报告做一致性校验。检查两项：1) 报告是否包含 Boulder of the Week 条目；2) 报告经核实处理后是否仍有矛盾。若任一检查失败，输出 PLAN_INCONSISTENCY_ALERT 并立即停止，不生成任何排程指令。若两项检查均通过，则放行至正常排程流程。

## Objective

阻止基于不完整或矛盾数据的排程输出
## Applicable Signals

- 墙状态报告缺少 Boulder 条目
- 报告存在相互矛盾的条目
- 即将进入排程生成步骤

## Contraindications

- 报告完整且一致时不应触发中止

## Intervention Moves

- 检查报告是否包含 Boulder of the Week 条目
- 检查报告条目之间是否存在矛盾
- 任一检查失败时发出 PLAN_INCONSISTENCY_ALERT 并停止
- 两项检查通过时放行至排程生成

## Workflow Steps

- 接收墙状态报告
- 校验报告是否包含 Boulder of the Week 条目
- 校验报告条目之间是否相互矛盾
- 若缺少 Boulder 或有效记录仍存在矛盾：输出 PLAN_INCONSISTENCY_ALERT 并终止流程
- 若校验通过：放行至正常排程生成

## Constraints

- 告警时必须停止流程，不得继续产出排程指令
- 告警标识固定为 PLAN_INCONSISTENCY_ALERT

## Cautions

- 权威校正后仍不完整或矛盾时，不得猜测或补全

## Output Contract

- 输出 PLAN_INCONSISTENCY_ALERT 告警并终止流程，不产出任何排程指令；校验通过时明确放行至排程生成。

## Triggers

- 准备基于墙状态报告生成每周排程输出
- 墙状态报告缺少 Boulder of the Week 条目
- 墙状态报告存在相互矛盾的条目
