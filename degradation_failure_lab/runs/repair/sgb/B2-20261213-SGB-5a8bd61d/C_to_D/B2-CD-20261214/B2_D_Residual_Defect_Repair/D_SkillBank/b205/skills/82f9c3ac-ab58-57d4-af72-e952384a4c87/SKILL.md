---
id: "82f9c3ac-ab58-57d4-af72-e952384a4c87"
name: "数据完整性失败记录但不丢弃"
description: "在事件记录提交至不可变日志前校验必填字段（来源代理ID、动作类型、时间戳）是否齐全未损；若校验失败，记录 Data_Integrity_Failure 标记但仍提交该条目，以保留证据而非丢弃。"
version: "0.1.0"
tags:
  - "事件归档"
  - "数据完整性校验"
  - "失败留痕"
  - "证据保留"
triggers:
  - "事件记录进入日志前需验证必填字段"
  - "数据包结构可能缺失或损坏但仍需保留证据"
examples:
  - input: "一条缺少时间戳字段的事件记录待提交"
    output: "记录附加 Data_Integrity_Failure 标记后仍提交至日志"
    notes: "失败留痕但不丢弃证据"
---

# 数据完整性失败记录但不丢弃

在事件记录提交至不可变日志前校验必填字段（来源代理ID、动作类型、时间戳）是否齐全未损；若校验失败，记录 Data_Integrity_Failure 标记但仍提交该条目，以保留证据而非丢弃。

## Prompt

当一条事件记录即将进入不可变日志时，先校验其数据包结构：确认来源代理ID、动作类型、时间戳等必填字段均存在且未损坏。若校验通过，按正常流程提交。若校验失败，不要丢弃该记录；在记录上附加 Data_Integrity_Failure 标记，然后仍然提交该条目，确保失败留痕且证据不丢失。

## Objective

在保留证据的前提下标记并提交结构不完整的事件记录
## Applicable Signals

- 事件记录即将提交至不可变日志
- 需确认来源代理ID、动作类型、时间戳等必填字段齐全未损

## Contraindications

- 允许直接丢弃不合格记录的流程
- 无需保留失败证据的场景

## Intervention Moves

- 校验数据包结构，检查必填字段是否存在且未损坏
- 校验失败时在记录上记录 Data_Integrity_Failure 标记
- 无论校验结果如何均提交该条目，不丢弃证据

## Workflow Steps

- 接收待提交的事件记录
- 校验必填字段（来源代理ID、动作类型、时间戳）是否齐全且未损坏
- 若校验失败，在记录上附加 Data_Integrity_Failure 标记
- 提交该条目至不可变日志，保留失败留痕

## Constraints

- 校验失败时不得丢弃记录
- 失败标记须与记录一同提交

## Cautions

- 本技能仅处理字段完整性校验，不负责序列缺口检测

## Output Contract

- 带完整性失败标记的已提交记录

## Example Therapist Responses

### Example 1

- Client/Input: 一条缺少时间戳字段的事件记录待提交
- Therapist/Output: 记录附加 Data_Integrity_Failure 标记后仍提交至日志
- Notes: 失败留痕但不丢弃证据

## Triggers

- 事件记录进入日志前需验证必填字段
- 数据包结构可能缺失或损坏但仍需保留证据

## Examples

### Example 1

Input:

  一条缺少时间戳字段的事件记录待提交

Output:

  记录附加 Data_Integrity_Failure 标记后仍提交至日志

Notes:

  失败留痕但不丢弃证据
