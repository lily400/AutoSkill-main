---
id: "640f78bd-5c5c-5f29-87ca-72224b185e5f"
name: "Feed 导出配置解析与回退映射"
description: "解析单个 Scrapy feed 定义中的配置键，结合对应的全局设置回退值，确定该 feed 的完整导出配置（格式、编码、字段、缩进、批处理、过滤、覆盖、后处理等），并标明每个键的取值来源。在配置或校验 Scrapy feed 导出时使用。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-exports"
  - "配置解析"
  - "设置回退"
  - "知识参考"
triggers:
  - "需要确定某个 feed 定义中哪些键必填、哪些可回退到全局设置"
  - "排查 feed 导出格式、编码、字段或覆盖行为不符合预期"
  - "配置或校验 Scrapy feed 导出"
examples:
  - input: "feed 定义仅提供 `format: json`，未提供 `encoding`、`overwrite`，存储后端为本地文件系统"
    output: "`format`=json（显式提供）；`encoding`=回退 `FEED_EXPORT_ENCODING`；`overwrite`=False（本地文件系统默认）；其余键按回退或内置默认解析"
    notes: "`format` 必填，其余键按回退映射处理"
---

# Feed 导出配置解析与回退映射

解析单个 Scrapy feed 定义中的配置键，结合对应的全局设置回退值，确定该 feed 的完整导出配置（格式、编码、字段、缩进、批处理、过滤、覆盖、后处理等），并标明每个键的取值来源。在配置或校验 Scrapy feed 导出时使用。

## Prompt

给定一个 feed 定义（键值对）及可用的全局设置，逐键解析该 feed 的导出配置：
1. 先处理必填键 `format`（无回退值，缺失即视为配置无效）。
2. 对其余键按回退映射取值：`batch_item_count`→`FEED_EXPORT_BATCH_ITEM_COUNT`，`encoding`→`FEED_EXPORT_ENCODING`，`fields`→`FEED_EXPORT_FIELDS`，`indent`→`FEED_EXPORT_INDENT`，`store_empty`→`FEED_STORE_EMPTY`，`uri_params`→`FEED_URI_PARAMS`。
3. 处理无全局回退但可选的键：`item_classes`（未定义或为空则导出全部 item）、`item_filter`（默认使用 `ItemFilter`）、`item_export_kwargs`（传给对应 item exporter 类的关键字参数字典）、`postprocessing`（按列表顺序应用插件）。
4. 处理 `overwrite`：默认值依赖存储后端——本地文件系统为 `False`，FTP 为 `True`（部分 FTP 服务器可能不支持 APPE 追加），S3 为 `True`（不支持追加），GCS 为 `True`（不支持追加），标准输出为 `False`（不支持覆盖）。
5. 输出每个键的最终取值及其来源（显式提供 / 回退设置 / 后端默认 / 内置默认）。

## Objective

为每个 feed 定义解析出完整且正确的导出配置，并明确哪些键必填、哪些回退到全局设置
## Applicable Signals

- feed 定义中缺少某键，需判断是否有全局回退
- 导出格式、编码、字段、缩进或覆盖行为与预期不符
- 需要确认 `format` 是否必填
- 需要确认 `overwrite` 在不同存储后端下的默认行为

## Contraindications

- 需要实现自定义 exporter 或 storage 后端的具体代码
- 与 feed 导出配置无关的爬虫抓取逻辑

## Intervention Moves

- 校验 `format` 是否显式提供（必填，无回退）
- 按回退映射将可选键映射到对应全局设置
- 对无回退的可选键应用内置默认（如 `item_filter` 默认 `ItemFilter`）
- 按存储后端确定 `overwrite` 默认值
- 标注每个键的取值来源

## Workflow Steps

- 读取 feed 定义中的键值对
- 检查 `format` 是否存在，缺失则标记配置无效
- 对 `batch_item_count`、`encoding`、`fields`、`indent`、`store_empty`、`uri_params` 应用对应全局设置回退
- 对 `item_classes`、`item_filter`、`item_export_kwargs`、`postprocessing` 应用内置默认或保留显式值
- 根据存储后端确定 `overwrite` 默认值
- 汇总输出解析后的配置映射及每个键的取值来源

## Constraints

- `format` 为必填键，无回退值
- `postprocessing` 插件按列表顺序应用
- `item_classes` 未定义或为空时导出全部 item
- `overwrite` 默认值依赖存储后端，不可统一假设

## Cautions

- 部分 FTP 服务器可能不支持 APPE 追加命令
- S3、GCS 与标准输出不支持追加，标准输出也不支持覆盖

## Output Contract

- 一份按 feed 解析后的配置映射，标明每个键的取值来源（显式提供或回退设置）

## Example Therapist Responses

### Example 1

- Client/Input: feed 定义仅提供 `format: json`，未提供 `encoding`、`overwrite`，存储后端为本地文件系统
- Therapist/Output: `format`=json（显式提供）；`encoding`=回退 `FEED_EXPORT_ENCODING`；`overwrite`=False（本地文件系统默认）；其余键按回退或内置默认解析
- Notes: `format` 必填，其余键按回退映射处理

## Triggers

- 需要确定某个 feed 定义中哪些键必填、哪些可回退到全局设置
- 排查 feed 导出格式、编码、字段或覆盖行为不符合预期
- 配置或校验 Scrapy feed 导出

## Examples

### Example 1

Input:

  feed 定义仅提供 `format: json`，未提供 `encoding`、`overwrite`，存储后端为本地文件系统

Output:

  `format`=json（显式提供）；`encoding`=回退 `FEED_EXPORT_ENCODING`；`overwrite`=False（本地文件系统默认）；其余键按回退或内置默认解析

Notes:

  `format` 必填，其余键按回退映射处理
