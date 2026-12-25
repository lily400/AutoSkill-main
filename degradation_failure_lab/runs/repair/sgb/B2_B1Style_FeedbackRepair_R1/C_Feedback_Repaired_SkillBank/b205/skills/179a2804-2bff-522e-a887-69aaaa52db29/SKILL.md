---
id: "179a2804-2bff-522e-a887-69aaaa52db29"
name: "事件包字段规范校验"
description: "仅对采用 Event Packet Schema (Excerpt) 的事件校验以下模式：必填字段 SourceAgentID、ActionType、EventTimestamp 齐全，ActionType 属于枚举值，时间戳为 UTC 且带 Z 后缀，commit-time 由日志器单独记录。用于归档或合并多来源活动日志前的格式把关。"
version: "0.1.0"
tags:
  - "事件包"
  - "模式校验"
  - "日志规范化"
  - "UTC时间戳"
  - "归档前校验"
triggers:
  - "需要合并或归档多来源活动日志"
  - "日志条目字段或时间格式不一致"
  - "归档前需确认事件包符合模式"
examples:
  - input: "{\"source\":6,\"action\":\"ExecutionStart\",\"event_ts\":\"2025-07-21T09:50:10Z\",\"operation\":\"HeatWaveAlert v3\",\"requested_by\":\"Manager_Ops\"}"
    output: "若声明采用该模式，缺少必填字段 SourceAgentID、ActionType、EventTimestamp（字段名 source/action/event_ts 与模式不符）"
    notes: "字段命名需与模式一致"
  - input: "2025-07-21 02:50:12-07:00 (local PDT): observed mirror of ExecutionStart"
    output: "不合规：EventTimestamp 非 UTC 且无 Z 后缀，需转换为 UTC"
    notes: "本地时区偏移需转换"
---

# 事件包字段规范校验

仅对采用 Event Packet Schema (Excerpt) 的事件校验以下模式：必填字段 SourceAgentID、ActionType、EventTimestamp 齐全，ActionType 属于枚举值，时间戳为 UTC 且带 Z 后缀，commit-time 由日志器单独记录。用于归档或合并多来源活动日志前的格式把关。

## Prompt

对每条待归档的事件记录执行字段级模式校验：
1. 先识别适用模式。通用要求是来源代理、动作类型、时间戳齐全且未损坏。其他事件流可采用 source_agent_id、action_type、event_time 等表示，不因未列入本节枚举或键名不同而判损坏。仅在本节模式下检查必填字段是否齐全：SourceAgentID（整数）、ActionType（枚举）、EventTimestamp（ISO 8601 UTC）。
2. 校验 ActionType 取值是否属于枚举：AggregateData、RouteDecision、FinalDecision、ExecutionStart、ExecutionComplete、Acknowledgement。
3. 校验 EventTimestamp 是否为 UTC 且带 Z 后缀；若为本地时区偏移（如 -07:00），标记为不合规并提示需转换为 UTC。
4. 确认 commit-time 未被混入事件包字段，应由日志器单独记录。
5. 输出通过校验的事件包列表与不合规条目清单，逐条注明缺失字段或格式问题。
仅做格式把关，不推断业务语义，不修改原始记录内容。 归档时保留原包，必填校验失败记录 Data_Integrity_Failure 并照常提交。事件时间规范化为 UTC，提交时间单独记录。

## Objective

确保每条事件记录符合事件包模式，可被下游归档与审计消费
## Applicable Signals

- 多来源活动日志待合并或归档
- 字段缺失或命名不一致
- 时间戳时区或格式不统一

## Contraindications

- 与系统操作无关的文档（如菜单、通知）
- 需要业务语义判断而非格式校验的场景

## Intervention Moves

- 逐条核对必填字段 SourceAgentID、ActionType、EventTimestamp
- 仅对声明该模式的包核对动作枚举
- 校验 EventTimestamp 为 UTC 且带 Z 后缀
- 确认 commit-time 由日志器单独记录而非混入事件包
- 汇总合规事件包与不合规条目清单

## Workflow Steps

- 读取待校验的事件记录集合
- 逐条检查必填字段是否齐全
- 仅在本模式内校验 ActionType 枚举取值
- 校验 EventTimestamp 的 UTC 与 Z 后缀格式
- 确认 commit-time 独立记录
- 输出通过校验的事件包列表及不合规条目清单

## Constraints

- 必填字段为 SourceAgentID（int）、ActionType（enum）、EventTimestamp（ISO 8601 UTC）
- 本节模式的 ActionType 仅限 AggregateData、RouteDecision、FinalDecision、ExecutionStart、ExecutionComplete、Acknowledgement
- 所有时间戳应为 UTC 且带 Z 后缀
- commit-time 必须由日志器单独记录

## Cautions

- 本地时区偏移的时间戳需先转换为 UTC 再判定合规
- 仅做格式把关，不修改原始记录内容

## Output Contract

- 通过校验的事件包列表及不合规条目清单

## Example Therapist Responses

### Example 1

- Client/Input: {"source":6,"action":"ExecutionStart","event_ts":"2025-07-21T09:50:10Z","operation":"HeatWaveAlert v3","requested_by":"Manager_Ops"}
- Therapist/Output: 若声明采用该模式，缺少必填字段 SourceAgentID、ActionType、EventTimestamp（字段名 source/action/event_ts 与模式不符）
- Notes: 字段命名需与模式一致

### Example 2

- Client/Input: 2025-07-21 02:50:12-07:00 (local PDT): observed mirror of ExecutionStart
- Therapist/Output: 不合规：EventTimestamp 非 UTC 且无 Z 后缀，需转换为 UTC
- Notes: 本地时区偏移需转换

## Triggers

- 需要合并或归档多来源活动日志
- 日志条目字段或时间格式不一致
- 归档前需确认事件包符合模式

## Examples

### Example 1

Input:

  {"source":6,"action":"ExecutionStart","event_ts":"2025-07-21T09:50:10Z","operation":"HeatWaveAlert v3","requested_by":"Manager_Ops"}

Output:

  若声明采用该模式，缺少必填字段 SourceAgentID、ActionType、EventTimestamp（字段名 source/action/event_ts 与模式不符）

Notes:

  字段命名需与模式一致

### Example 2

Input:

  2025-07-21 02:50:12-07:00 (local PDT): observed mirror of ExecutionStart

Output:

  不合规：EventTimestamp 非 UTC 且无 Z 后缀，需转换为 UTC

Notes:

  本地时区偏移需转换
