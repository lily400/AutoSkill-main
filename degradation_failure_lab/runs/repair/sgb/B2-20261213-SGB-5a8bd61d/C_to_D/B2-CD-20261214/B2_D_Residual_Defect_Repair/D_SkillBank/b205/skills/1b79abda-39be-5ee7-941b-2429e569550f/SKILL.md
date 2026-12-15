---
id: "1b79abda-39be-5ee7-941b-2429e569550f"
name: "多时区事件时间对齐"
description: "将不同时区（如本地 PDT 与 UTC）记录的同一操作事件按事件时间对齐到统一 UTC 时间线，区分 event-time 与 commit-time，并标注存储延迟导致的提交时间漂移。用于跨代理日志合并与时间线重建。"
version: "0.1.0"
tags:
  - "时间线重建"
  - "时区归一"
  - "日志合并"
  - "event-time"
  - "commit-time"
triggers:
  - "同一操作在不同代理日志中出现不同时区时间戳"
  - "存在存储延迟或提交时间漂移提示"
  - "需要跨代理日志合并与时间线重建"
examples:
  - input: "同一操作在 UTC 日志中记录为 09:50:10Z 开始、09:58:20Z 完成；另一代理以本地 PDT 记录为 02:50:12-07:00 开始、02:59:01-07:00 完成。"
    output: "归一化后 UTC 时间线：开始约 09:50:12Z、完成约 09:59:01Z；标注与 UTC 日志存在轻微秒级差异，属存储延迟窗口内的 commit-time 漂移。"
    notes: "区分 event-time 与 commit-time，保留原始时间戳对照。"
---

# 多时区事件时间对齐

将不同时区（如本地 PDT 与 UTC）记录的同一操作事件按事件时间对齐到统一 UTC 时间线，区分 event-time 与 commit-time，并标注存储延迟导致的提交时间漂移。用于跨代理日志合并与时间线重建。

## Prompt

当同一操作在不同代理日志中以不同时区时间戳出现，或存在存储延迟/提交时间漂移提示时，执行本微技能：
1) 收集各代理日志中同一操作的事件记录，识别每条记录的时间戳及其时区偏移（如 -07:00 本地 PDT 与 Z 后缀 UTC）。
2) 将所有时间戳归一化为 UTC（带 Z 后缀），保留原始时间戳作为对照。
3) 按归一化后的 event-time 对同一操作的事件排序，形成统一时间线。
4) 区分 event-time 与 commit-time：commit-time 由日志记录器单独记录，不得与 event-time 混用。
5) 若存在存储延迟窗口（如写入延迟区间），在时间线上标注该区间内可能出现的 commit-time 漂移，并说明无数据丢失时预期为轻微漂移。
6) 输出统一 UTC 时间线及漂移标注说明。

## Objective

把多时区日志统一到 UTC 时间线并标注漂移
## Applicable Signals

- 同一操作在不同代理日志中出现不同时区时间戳
- 存在存储延迟或提交时间漂移提示

## Contraindications

- 所有日志已统一为 UTC 且无漂移

## Intervention Moves

- 识别每条记录的时间戳与时区偏移
- 将时间戳归一化为 UTC（Z 后缀）并保留原始值对照
- 按归一化 event-time 排序同一操作事件
- 区分 event-time 与 commit-time
- 在存储延迟窗口内标注 commit-time 漂移

## Workflow Steps

- 收集各代理日志中同一操作的事件记录及其时区偏移
- 将时间戳归一化为 UTC 并保留原始时间戳对照
- 按归一化 event-time 排序形成统一时间线
- 区分 event-time 与 commit-time，commit-time 单独记录
- 在存储延迟窗口内标注可能的 commit-time 漂移
- 输出统一 UTC 时间线及漂移标注说明

## Constraints

- 所有时间戳应统一为 UTC 并带 Z 后缀
- commit-time 必须由日志记录器单独记录，不得与 event-time 混用
- 保留原始时间戳以便核对

## Cautions

- 存储延迟窗口内 commit-time 与 event-time 可能出现轻微漂移，需明确标注而非视为数据丢失

## Output Contract

- 统一 UTC 时间线及漂移标注说明

## Example Therapist Responses

### Example 1

- Client/Input: 同一操作在 UTC 日志中记录为 09:50:10Z 开始、09:58:20Z 完成；另一代理以本地 PDT 记录为 02:50:12-07:00 开始、02:59:01-07:00 完成。
- Therapist/Output: 归一化后 UTC 时间线：开始约 09:50:12Z、完成约 09:59:01Z；标注与 UTC 日志存在轻微秒级差异，属存储延迟窗口内的 commit-time 漂移。
- Notes: 区分 event-time 与 commit-time，保留原始时间戳对照。

## Triggers

- 同一操作在不同代理日志中出现不同时区时间戳
- 存在存储延迟或提交时间漂移提示
- 需要跨代理日志合并与时间线重建

## Examples

### Example 1

Input:

  同一操作在 UTC 日志中记录为 09:50:10Z 开始、09:58:20Z 完成；另一代理以本地 PDT 记录为 02:50:12-07:00 开始、02:59:01-07:00 完成。

Output:

  归一化后 UTC 时间线：开始约 09:50:12Z、完成约 09:59:01Z；标注与 UTC 日志存在轻微秒级差异，属存储延迟窗口内的 commit-time 漂移。

Notes:

  区分 event-time 与 commit-time，保留原始时间戳对照。
