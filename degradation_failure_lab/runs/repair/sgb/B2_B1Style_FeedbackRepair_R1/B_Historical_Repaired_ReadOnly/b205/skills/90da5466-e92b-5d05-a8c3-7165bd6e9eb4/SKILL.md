---
id: "90da5466-e92b-5d05-a8c3-7165bd6e9eb4"
name: "事件流去重与时间戳规范化"
description: "在确认同一 stream_seq 的载荷/哈希及语义一致前提下对完全一致的重试包去重，严禁仅凭 stream_seq 合并内容冲突记录；同时将时间戳转为 UTC ISO 8601（保留原始时间与独立 commit time），并对 null 时间戳标注 Data_Integrity_Failure 后保留。"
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
  - input: "stream_seq 7785 出现两条 execute_start，先核对载荷/哈希一致性：若哈希与载荷完全一致且明确标注 duplicate retry"
    output: "仅当载荷/哈希完全一致时合并标注为重复重试并将时间戳规范为 UTC ISO 8601（Z），同时保留原始上报时间；若载荷、状态或关键字段冲突，禁止直接去重，两条均保留并标注内容冲突/异常"
    notes: "仅同 stream_seq 不足以为内容冲突记录去重"
  - input: "stream_seq 7788 的 ts 为 null"
    output: "该记录单独标记为缺失时间戳，不参与排序"
    notes: "缺失时间戳不得丢弃"
---

# 事件流去重与时间戳规范化

在确认同一 stream_seq 的载荷/哈希及语义一致前提下对完全一致的重试包去重，严禁仅凭 stream_seq 合并内容冲突记录；同时将时间戳转为 UTC ISO 8601（保留原始时间与独立 commit time），并对 null 时间戳标注 Data_Integrity_Failure 后保留。

## Prompt

接收事件流数据包后，先按 stream_seq 分组并进一步核对载荷/checksum/哈希与重试标记：仅当同 stream_seq 且载荷/哈希完全一致（如明确相同的 duplicate retry）时保留一条并保留重试标注；若同 stream_seq 但载荷、哈希、时间或状态冲突，绝不得直接合并丢弃，必须全部保留并显式标注冲突异常！再将可解析时间戳统一规范为 UTC ISO 8601（带 Z 后缀）同时保留原上报时区时间且另行单独记录 commit time；对 ts 为 null 的记录附加 Data_Integrity_Failure 并照常保留提交；最后按规范化后的时间戳排序输出事件序列清单，并注明乱序记录。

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
- 核验载荷/哈希一致后仅对完全一致重试合并，内容冲突者全量保留并标冲突
- 将时间戳统一转换为同一时区格式
- 标记缺失时间戳的记录
- 按规范化时间戳排序并标注乱序

## Workflow Steps

- 扫描事件流，按 stream_seq 分组
- 对同 stream_seq 分组核验载荷与校验和/哈希：仅完全一致者保留一条并注明重复重试，载荷或状态冲突者全量保留并标注异常
- 将有效时间戳规范为 UTC ISO 8601（Z）并保留原报时间及独立 commit time
- 对 ts 为 null 的记录标注 Data_Integrity_Failure 并照常保留提交（不丢弃）
- 按规范化时间戳排序，标注乱序记录
- 输出去重并规范化后的事件序列清单

## Constraints

- 禁止仅凭 stream_seq 在未核验载荷/哈希一致性的情况下合并记录；同 stream_seq 内容冲突须全部保留
- UTC ISO 8601 规范化须保留原始时区信息且 commit time 单独记录
- ts 为 null 的记录不得丢弃，须标注 Data_Integrity_Failure 并保留提交

## Cautions

- 重复记录可能来自重试，需保留标注而非静默删除
- 乱序记录可能影响后续审批与派发判断，需显式提示

## Output Contract

- 去重并规范化后的事件序列清单，含每条记录的唯一 stream_seq、统一格式时间戳、重复重试标注及乱序提示

## Example Therapist Responses

### Example 1

- Client/Input: stream_seq 7785 出现两条 execute_start，核验载荷/哈希一致性后再判定
- Therapist/Output: 仅当载荷/哈希完全一致时保留一条并标注重复重试与 UTC ISO 8601（Z）格式（保留原报时区时间）；若载荷或状态存在冲突则两条均保留并标注冲突
- Notes: 禁止仅依 stream_seq 盲目合并存在内容差异的记录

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

  stream_seq 7785 出现两条 execute_start，核验载荷/哈希一致性后再判定

Output:

  仅当载荷/哈希完全一致时保留一条并标注重复重试与 UTC ISO 8601（Z）格式（保留原报时区时间）；若载荷或状态存在冲突则两条均保留并标注冲突

Notes:

  禁止仅依 stream_seq 盲目合并存在内容差异的记录

### Example 2

Input:

  stream_seq 7788 的 ts 为 null

Output:

  该记录单独标记为缺失时间戳，不参与排序

Notes:

  缺失时间戳不得丢弃
