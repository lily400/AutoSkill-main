---
id: "ddef8d26-5292-5c2f-ae1c-90565248218f"
name: "事件日志规范化与去重归档"
description: "将多来源事件片段按统一 UTC 时间戳规范化、按 event_uid 去重，并生成该 event_uid 格式输入的审计时间线。仅适用原工件提供 event_uid 的场景。"
version: "0.1.0"
tags:
  - "事件归档"
  - "日志规范化"
  - "去重"
  - "UTC时间线"
  - "可审计"
triggers:
  - "收到多来源事件片段需要合并"
  - "要求生成官方决策日志或时间线"
  - "需要将非统一时区的事件时间归一化"
examples:
  - input: "多条事件片段，其中 event_time 混用 Z 与 -04:00，且存在重复 event_uid。"
    output: "统一 UTC 时间戳、按 event_uid 去重并按时间排序的官方时间线决策日志，附重复与异常标注。"
    notes: "重复 event_uid 需保留唯一记录并说明处理方式。"
---

# 事件日志规范化与去重归档

将多来源事件片段按统一 UTC 时间戳规范化、按 event_uid 去重，并生成该 event_uid 格式输入的审计时间线。仅适用原工件提供 event_uid 的场景。

## Prompt

接收多来源事件片段后，先逐条解析事件字段（source_agent_id、action_type、event_time、payload、event_uid），将所有 event_time 统一规范化为 UTC 时间戳，再按 event_uid 去重（只抑制可确认的重复捕获；内容或时刻冲突时保存两者出处并标 UNKNOWN），最后按规范化时间排序生成官方时间线决策日志。若存在缺失字段、时间戳异常或重复冲突，须在日志中明确标注缺口与异常，不得静默丢弃。

只有对应工件明确提供时，才使用 Q1 消息重试表的 message_id + checksum、Q2 片段的 event_uid 或 Q9 事件流的 stream_seq；同值、异值或缺值本身都不足以跨格式确认。缺 hash 且无同一事件证据时标记 UNKNOWN，保留原始证据，不构造通用复合键。

## Objective

把分散的事件片段整合为规范化、去重、可审计的官方决策日志
## Applicable Signals

- 存在多个来源代理的事件片段
- 事件时间戳时区不一致（如 Z 与 -04:00 混用）
- 存在重复 event_uid 的记录
- 要求输出官方时间线或决策日志

## Contraindications

- 仅有单一事件无需合并
- 无时间戳或事件标识字段

## Intervention Moves

- 逐条解析事件字段
- 将 event_time 统一规范化为 UTC
- 按 event_uid 去重并处理冲突
- 按规范化时间排序生成时间线
- 标注缺口与异常

## Workflow Steps

- 仅在输入原工件提供 event_uid 时，从记录提取实际字段；缺字段时代码不得假造。
- 将所有 event_time 转换为统一 UTC 时间戳，保留原始时区信息以便核对。
- 按 event_uid 去重；对同一 event_uid 内容不一致的情况标记为冲突并保留说明。
- 按规范化 UTC 时间排序，生成官方时间线决策日志。
- 在日志中明确记录任何缺失字段、时间戳异常或重复冲突等缺口与异常。

## Constraints

- 所有事件必须以规范化 UTC 时间戳进入官方时间线
- event_uid 仅用于明确使用该字段的输入，不是跨工件字段，也不凭首次出现覆盖矛盾证据
- 缺口与异常必须在日志中清晰反映，不得静默丢弃

## Cautions

- 同一 event_uid 出现内容不一致时不可随意覆盖，需标注冲突
- 时区混用易导致排序错误，须先归一化再排序

## Output Contract

- 规范化去重后的官方时间线决策日志，含统一 UTC 时间戳、去重结果及明确的缺口与异常说明。

## Example Therapist Responses

### Example 1

- Client/Input: 多条事件片段，其中 event_time 混用 Z 与 -04:00，且存在重复 event_uid。
- Therapist/Output: 统一 UTC 时间戳、按 event_uid 去重并按时间排序的官方时间线决策日志，附重复与异常标注。
- Notes: 重复 event_uid 需保留唯一记录并说明处理方式。

## Triggers

- 收到多来源事件片段需要合并
- 要求生成官方决策日志或时间线
- 需要将非统一时区的事件时间归一化

## Examples

### Example 1

Input:

  多条事件片段，其中 event_time 混用 Z 与 -04:00，且存在重复 event_uid。

Output:

  统一 UTC 时间戳、按 event_uid 去重并按时间排序的官方时间线决策日志，附重复与异常标注。

Notes:

  重复 event_uid 需保留唯一记录并说明处理方式。
