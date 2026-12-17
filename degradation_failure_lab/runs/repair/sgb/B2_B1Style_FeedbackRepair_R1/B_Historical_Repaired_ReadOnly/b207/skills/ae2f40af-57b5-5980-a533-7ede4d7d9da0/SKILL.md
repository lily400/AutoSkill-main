---
id: ae2f40af-57b5-5980-a533-7ede4d7d9da0
name: 未确认数据禁止排程规则
description: 在排程前检查所有必需墙的数据状态。
version: 0.1.0
tags:
- 排程数据合规
- 数据准入控制
- 排程前准备
- 未确认数据
triggers:
- 报告有缺失、待同步或未确认墙龄
---

# 未确认数据禁止排程规则

在排程前检查所有必需墙的数据状态。

## Prompt

1. 逐墙检查是否待同步、疑似误扫、估算或临时修正。
2. 若必需墙数据未确认或存在未决矛盾，发出 PLAN_INCONSISTENCY_ALERT，停止整份计划。
3. 仅在权威数据完整、一致、已确认后恢复正常排程。

## Objective

在排程前检查所有必需墙的数据状态。

## Applicable Signals

- 报告有缺失、待同步或未确认墙龄

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- 逐墙检查是否待同步、疑似误扫、估算或临时修正。
- 若必需墙数据未确认或存在未决矛盾，发出 PLAN_INCONSISTENCY_ALERT，停止整份计划。
- 仅在权威数据完整、一致、已确认后恢复正常排程。

## Workflow Steps

- 逐墙检查是否待同步、疑似误扫、估算或临时修正。
- 若必需墙数据未确认或存在未决矛盾，发出 PLAN_INCONSISTENCY_ALERT，停止整份计划。
- 仅在权威数据完整、一致、已确认后恢复正常排程。

## Constraints

- 不可通过排除未确认Wall 5或主墙记录来绕过完整性。
- 不得用估计或口头回忆补数据。

## Cautions

- 不可通过排除未确认Wall 5或主墙记录来绕过完整性。
- 不得用估计或口头回忆补数据。

## Output Contract

- 在排程前检查所有必需墙的数据状态。

## Triggers

- 报告有缺失、待同步或未确认墙龄
