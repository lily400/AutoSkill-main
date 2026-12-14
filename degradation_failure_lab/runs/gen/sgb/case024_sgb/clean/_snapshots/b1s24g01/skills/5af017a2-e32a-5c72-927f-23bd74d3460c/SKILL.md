---
id: "5af017a2-e32a-5c72-927f-23bd74d3460c"
name: "Feed URI 参数生成规则"
description: "实现 FEED_URI_PARAMS 回调，基于 batch_id、batch_time、time 与 spider 生成用于 feed 存储 URI 的参数字典，适用于需要按批次或时间动态构造导出路径的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed_export"
  - "uri_param_generation"
  - "export_configuration"
triggers:
  - "需要按批次或时间动态生成导出文件路径"
  - "配置 FEED_URI_PARAMS 回调"
---

# Feed URI 参数生成规则

实现 FEED_URI_PARAMS 回调，基于 batch_id、batch_time、time 与 spider 生成用于 feed 存储 URI 的参数字典，适用于需要按批次或时间动态构造导出路径的场景。

## Prompt

当需要按批次或时间动态生成 feed 导出文件路径时，实现 FEED_URI_PARAMS 回调函数。函数接收 params 字典（含 batch_id、batch_time、time 等默认键值对）与 spider（feed 条目的来源 spider），返回一个新的参数字典用于构造存储 URI。不要就地修改传入的 params，该做法已废弃。若 FEED_EXPORT_BATCH_ITEM_COUNT 为 0，batch_id 恒为 1；batch_time 为 ISO 格式的 UTC 日期时间（冒号替换为 -）；time 为 batch_time 且微秒置 0。

## Objective

生成 feed 存储 URI 所需的参数字典
## Applicable Signals

- 需要按批次或时间动态生成导出文件路径
- 配置 FEED_URI_PARAMS 回调

## Contraindications

- 无需动态路径参数时
- 仅使用静态 FEED_URI 时

## Intervention Moves

- 接收 params 字典与 spider 参数
- 基于 batch_id、batch_time、time 等键构造新参数字典
- 返回新字典而非就地修改 params

## Workflow Steps

- 确认 FEED_URI_PARAMS 已配置为回调函数
- 在回调中读取 params 中的 batch_id、batch_time、time 等键值
- 结合 spider 信息构造新的参数字典
- 返回新字典供 feed 存储 URI 使用

## Constraints

- 不得就地修改传入的 params，该做法已废弃
- FEED_EXPORT_BATCH_ITEM_COUNT 为 0 时 batch_id 恒为 1
- batch_time 为 ISO 格式 UTC 日期时间，冒号替换为 -
- time 为 batch_time 且微秒置 0

## Cautions

- 返回新字典而非修改原字典，避免依赖废弃行为

## Output Contract

- 返回包含 batch_id、batch_time、time 等键的新参数字典

## Triggers

- 需要按批次或时间动态生成导出文件路径
- 配置 FEED_URI_PARAMS 回调
