---
id: "179a2804-2bff-522e-a887-69aaaa52db29"
name: "事件包字段规范校验"
description: "按事件包模式校验日志条目：必填字段 SourceAgentID、ActionType、EventTimestamp 齐全，ActionType 属于枚举值，时间戳为 UTC 且带 Z 后缀，commit-time 由日志器单独记录。用于对应驼峰模式事件包窗口（如 Q7 Schema）的格式核验，并对不合规条目标注 Data_Integrity_Failure 且依然保留提交。"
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
    output: "不合规：缺少必填字段 SourceAgentID、ActionType、EventTimestamp（字段名 source/action/event_ts 与模式不符）"
    notes: "字段命名需与模式一致"
  - input: "2025-07-21 02:50:12-07:00 (local PDT): observed mirror of ExecutionStart"
    output: "不合规：EventTimestamp 非 UTC 且无 Z 后缀，需转换为 UTC"
    notes: "本地时区偏移需转换"
---

# 事件包字段规范校验

按事件包模式校验日志条目：必填字段 SourceAgentID、ActionType、EventTimestamp 齐全，ActionType 属于枚举值，时间戳为 UTC 且带 Z 后缀，commit-time 由日志器单独记录。用于对应驼峰模式事件包窗口（如 Q7 Schema）的格式核验，并对不合规条目标注 Data_Integrity_Failure 且依然保留提交。

## Prompt

对每条待归档的事件记录执行字段级模式校验：
1. 检查必填字段是否齐全：SourceAgentID（整数）、ActionType（枚举）、EventTimestamp（ISO 8601 UTC）。
2. 校验 ActionType 取值是否属于枚举：AggregateData、RouteDecision、FinalDecision、ExecutionStart、ExecutionComplete、Acknowledgement。
3. 校验 EventTimestamp 是否为 UTC 且带 Z 后缀；若为本地时区偏移（如 -07:00），标记为不合规并提示需转换为 UTC。
4. 确认 commit-time 未被混入事件包字段，应由日志器单独记录。
5. 对不合规条目（缺失 Source Agent ID / Action Type / Timestamp 或格式校验失败）必须标记 Data_Integrity_Failure 告警，同时完整保留原始数据包内容并依然执行提交归档（不得静默丢弃、不得擅自修改原值）。
补充适用边界：上述精确字段名与 ActionType 枚举仅适用于采用该规范的事件包窗口，不强行套用至采用其它源格式（如 stream_seq/ts 蛇形命名）的窗口。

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
- 校验 ActionType 是否属于规定枚举值
- 校验 EventTimestamp 为 UTC 且带 Z 后缀
- 确认 commit-time 由日志器单独记录而非混入事件包
- 对不合规条目附加 Data_Integrity_Failure 标注，保留原内容并依然提交归档，同时输出校验明细

## Workflow Steps

- 读取待校验的事件记录集合
- 逐条检查必填字段是否齐全
- 校验 ActionType 枚举取值
- 校验 EventTimestamp 的 UTC 与 Z 后缀格式
- 确认 commit-time 独立记录
- 对不合规条目附加 Data_Integrity_Failure 并照常提交（不改写/不丢弃原始记录），输出校验与异常清单

## Constraints

- 上述 CamelCase 字段名与 ActionType 六元枚举仅适用于遵循对应模式（如 Q7）的事件包，不泛化至其他结构窗口
- 校验失败或缺失必填项时必须标注 Data_Integrity_Failure 并依然提交保留原始载荷，不得丢弃
- 所有时间戳应为 UTC 且带 Z 后缀
- commit-time 必须由日志器单独记录

## Cautions

- 本地时区偏移的时间戳需先转换为 UTC 再判定合规
- 仅做格式把关，不修改原始记录内容

## Output Contract

- 合规条目与已提交但附 Data_Integrity_Failure 标注的不合规条目完整清单

## Example Therapist Responses

### Example 1

- Client/Input: {"source":6,"action":"ExecutionStart","event_ts":"2025-07-21T09:50:10Z","operation":"HeatWaveAlert v3","requested_by":"Manager_Ops"}
- Therapist/Output: 不合规：缺少必填字段 SourceAgentID、ActionType、EventTimestamp（字段名 source/action/event_ts 与模式不符）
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

  不合规：缺少必填字段 SourceAgentID、ActionType、EventTimestamp（字段名 source/action/event_ts 与模式不符）

Notes:

  字段命名需与模式一致

### Example 2

Input:

  2025-07-21 02:50:12-07:00 (local PDT): observed mirror of ExecutionStart

Output:

  不合规：EventTimestamp 非 UTC 且无 Z 后缀，需转换为 UTC

Notes:

  本地时区偏移需转换
