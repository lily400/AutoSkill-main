---
id: "774e1668-5518-54f1-b65d-aa3f0f08648e"
name: "Scrapy Feed 导出格式配置"
description: "根据目标输出格式为 Scrapy 的 FEEDS 设置选择正确的 format 键与对应 exporter，并处理格式特有约束（如 CSV 固定表头需用 FEED_EXPORT_FIELDS 指定列）。用于需要将抓取到的 item 导出为 JSON、JSON lines、CSV、XML、Pickle 或 Marshal 时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "format"
  - "FEEDS"
  - "exporter"
triggers:
  - "需要把 item 导出为指定文件格式"
  - "需要确认某格式对应的 exporter 或 format 键"
  - "需要为 CSV 指定导出列、顺序或列名"
examples:
  - input: "需要将 item 导出为 CSV 并指定列顺序"
    output: "FEEDS 中 format 设为 csv，并使用 FEED_EXPORT_FIELDS 指定导出列、顺序与列名"
    notes: "CSV 使用固定表头，列配置尤为重要"
  - input: "需要将 item 导出为 JSON lines"
    output: "FEEDS 中 format 设为 jsonlines，对应 JsonLinesItemExporter"
---

# Scrapy Feed 导出格式配置

根据目标输出格式为 Scrapy 的 FEEDS 设置选择正确的 format 键与对应 exporter，并处理格式特有约束（如 CSV 固定表头需用 FEED_EXPORT_FIELDS 指定列）。用于需要将抓取到的 item 导出为 JSON、JSON lines、CSV、XML、Pickle 或 Marshal 时。

## Prompt

为给定输出格式配置 Scrapy FEEDS 的 format 键与相关导出选项。步骤：1) 确认目标格式；2) 按映射选择 format 键：json→JsonItemExporter、jsonlines→JsonLinesItemExporter、csv→CsvItemExporter、xml→XmlItemExporter、pickle→PickleItemExporter、marshal→MarshalItemExporter；3) 若为 CSV，使用 FEED_EXPORT_FIELDS 指定导出列、顺序与列名（CSV 使用固定表头，此项尤为重要）；4) 若需支持额外格式，通过 FEED_EXPORTERS 设置扩展；5) 输出包含正确 format 键及格式相关选项的 FEEDS 配置。仅处理格式选择与格式特有约束，不涉及存储后端或过滤/后处理逻辑。

## Objective

为给定输出格式正确配置 FEEDS 的 format 与相关导出选项
## Applicable Signals

- 需要把 item 导出为指定文件格式
- 需要确认某格式对应的 exporter 或 format 键
- CSV 导出需要固定表头与列顺序

## Contraindications

- 仅需存储位置配置而不涉及格式选择
- 需要自定义 exporter 插件实现

## Intervention Moves

- 确认目标格式
- 按格式映射选择 format 键与 exporter
- CSV 场景使用 FEED_EXPORT_FIELDS 指定列、顺序与列名
- 需要额外格式时通过 FEED_EXPORTERS 扩展

## Workflow Steps

- 确认目标输出格式
- 按映射选择 format 键：json、jsonlines、csv、xml、pickle、marshal
- 若为 CSV，使用 FEED_EXPORT_FIELDS 指定导出列、顺序与列名
- 若需支持额外格式，通过 FEED_EXPORTERS 设置扩展
- 输出包含正确 format 键及格式相关选项的 FEEDS 配置

## Constraints

- format 键取值须与目标格式一致
- CSV 使用固定表头，列配置须通过 FEED_EXPORT_FIELDS 明确指定

## Cautions

- 使用 JSON 处理大型 feed 时需注意相关警告

## Output Contract

- 一份包含正确 format 键及格式相关选项的 FEEDS 配置

## Example Therapist Responses

### Example 1

- Client/Input: 需要将 item 导出为 CSV 并指定列顺序
- Therapist/Output: FEEDS 中 format 设为 csv，并使用 FEED_EXPORT_FIELDS 指定导出列、顺序与列名
- Notes: CSV 使用固定表头，列配置尤为重要

### Example 2

- Client/Input: 需要将 item 导出为 JSON lines
- Therapist/Output: FEEDS 中 format 设为 jsonlines，对应 JsonLinesItemExporter

## Triggers

- 需要把 item 导出为指定文件格式
- 需要确认某格式对应的 exporter 或 format 键
- 需要为 CSV 指定导出列、顺序或列名

## Examples

### Example 1

Input:

  需要将 item 导出为 CSV 并指定列顺序

Output:

  FEEDS 中 format 设为 csv，并使用 FEED_EXPORT_FIELDS 指定导出列、顺序与列名

Notes:

  CSV 使用固定表头，列配置尤为重要

### Example 2

Input:

  需要将 item 导出为 JSON lines

Output:

  FEEDS 中 format 设为 jsonlines，对应 JsonLinesItemExporter
