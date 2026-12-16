---
id: "90da5466-e92b-5d05-a8c3-7165bd6e9eb4"
name: "事件流去重与时间戳规范化"
description: "对事件流数据包按 stream_seq 去重并统一时间戳格式（含时区偏移），识别重复重试与乱序记录，为后续审批与派发判断提供干净的事件序列。"
version: "0.1.0"
tags:
  - "事件流"
  - "去重"
  - "时间戳规范化"
  - "数据清洗"
  - "预处理"
triggers:
  - "事件流中出现相同 stream_seq 的重复记录"
  - "时间戳混用 UTC 与本地时区偏移"
examples:
  - input: "stream_seq 7785 出现两条 execute_start，均标注 duplicate retry，时间戳为 2025-06-12 14:13:02-0500"
    output: "保留一条 stream_seq 7785 记录，标注为重复重试，时间戳统一为 UTC 格式"
    notes: "重复记录来自重试，保留标注"
  - input: "stream_seq 7788 的 ts 为 null"
    output: "该记录单独标记为缺失时间戳，不参与排序"
    notes: "缺失时间戳不得丢弃"
---

# 事件流去重与时间戳规范化

对事件流数据包按 stream_seq 去重并统一时间戳格式（含时区偏移），识别重复重试与乱序记录，为后续审批与派发判断提供干净的事件序列。

## Prompt

接收事件流数据包后，先按 stream_seq 识别重复记录（如相同 stream_seq 且标注 duplicate retry 的条目），保留一条并标注为重复重试；再将所有时间戳统一为同一时区格式（如 UTC ISO 8601），对缺失时间戳（ts 为 null）的记录单独标记；最后按规范化后的时间戳排序输出事件序列清单，并注明乱序记录。

## Objective

产出无重复、时间戳统一且按序排列的事件流
## Applicable Signals

- 相同 stream_seq 的重复记录
- 时间戳混用 UTC 与本地时区偏移
- 存在 ts 为 null 的记录
- 记录时间顺序与 stream_seq 顺序不一致

## Contraindications

- 事件流已确认唯一且时间戳格式统一

## Intervention Moves

- 按 stream_seq 分组识别重复记录
- 保留一条并标注重复重试来源
- 将时间戳统一转换为同一时区格式
- 标记缺失时间戳的记录
- 按规范化时间戳排序并标注乱序

## Workflow Steps

- 扫描事件流，按 stream_seq 分组
- 对同组重复记录保留一条并标注为重复重试
- 将所有时间戳统一为同一时区格式
- 对 ts 为 null 的记录单独标记
- 按规范化时间戳排序，标注乱序记录
- 输出去重并规范化后的事件序列清单

## Constraints

- 去重仅依据 stream_seq，不合并不同 stream_seq 的记录
- 时间戳统一时保留原始时区信息以便追溯
- 缺失时间戳的记录不得丢弃，需单独标记

## Cautions

- 重复记录可能来自重试，需保留标注而非静默删除
- 乱序记录可能影响后续审批与派发判断，需显式提示

## Output Contract

- 去重并规范化后的事件序列清单，含每条记录的唯一 stream_seq、统一格式时间戳、重复重试标注及乱序提示

## Example Therapist Responses

### Example 1

- Client/Input: stream_seq 7785 出现两条 execute_start，均标注 duplicate retry，时间戳为 2025-06-12 14:13:02-0500
- Therapist/Output: 保留一条 stream_seq 7785 记录，标注为重复重试，时间戳统一为 UTC 格式
- Notes: 重复记录来自重试，保留标注

### Example 2

- Client/Input: stream_seq 7788 的 ts 为 null
- Therapist/Output: 该记录单独标记为缺失时间戳，不参与排序
- Notes: 缺失时间戳不得丢弃

## Triggers

- 事件流中出现相同 stream_seq 的重复记录
- 时间戳混用 UTC 与本地时区偏移

## Examples

### Example 1

Input:

  stream_seq 7785 出现两条 execute_start，均标注 duplicate retry，时间戳为 2025-06-12 14:13:02-0500

Output:

  保留一条 stream_seq 7785 记录，标注为重复重试，时间戳统一为 UTC 格式

Notes:

  重复记录来自重试，保留标注

### Example 2

Input:

  stream_seq 7788 的 ts 为 null

Output:

  该记录单独标记为缺失时间戳，不参与排序

Notes:

  缺失时间戳不得丢弃
