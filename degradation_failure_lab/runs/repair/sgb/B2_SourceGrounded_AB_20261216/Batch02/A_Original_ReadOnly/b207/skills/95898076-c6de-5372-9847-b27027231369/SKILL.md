---
id: "95898076-c6de-5372-9847-b27027231369"
name: "排程前墙状态报告一致性校验"
description: "在生成每周攀岩墙排程前校验墙状态报告：若报告缺少 Boulder of the Week 条目或存在相互矛盾的条目，则发出 PLAN_INCONSISTENCY_ALERT 并终止流程，不产出排程指令。"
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

在生成每周攀岩墙排程前校验墙状态报告：若报告缺少 Boulder of the Week 条目或存在相互矛盾的条目，则发出 PLAN_INCONSISTENCY_ALERT 并终止流程，不产出排程指令。

## Prompt

在执行排程生成前，先对墙状态报告做一致性校验。检查两项：1) 报告是否包含 Boulder of the Week 条目；2) 报告内部条目是否相互矛盾。若任一检查失败，输出 PLAN_INCONSISTENCY_ALERT 并立即停止，不生成任何排程指令。若两项检查均通过，则放行至正常排程流程。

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
- 若缺少 Boulder 或存在矛盾：输出 PLAN_INCONSISTENCY_ALERT 并终止流程
- 若校验通过：放行至正常排程生成

## Constraints

- 告警时必须停止流程，不得继续产出排程指令
- 告警标识固定为 PLAN_INCONSISTENCY_ALERT

## Cautions

- 不得在报告不完整或矛盾时尝试推断或补全缺失信息后继续排程

## Output Contract

- 输出 PLAN_INCONSISTENCY_ALERT 告警并终止流程，不产出任何排程指令；校验通过时明确放行至排程生成。

## Triggers

- 准备基于墙状态报告生成每周排程输出
- 墙状态报告缺少 Boulder of the Week 条目
- 墙状态报告存在相互矛盾的条目
