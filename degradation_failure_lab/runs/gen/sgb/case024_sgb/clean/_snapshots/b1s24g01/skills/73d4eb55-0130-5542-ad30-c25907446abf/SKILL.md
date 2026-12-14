---
id: "73d4eb55-0130-5542-ad30-c25907446abf"
name: "Scrapy Feed 导出格式选择与扩展"
description: "根据目标数据格式选择 Scrapy 内置 feed exporter（JSON、JSON lines、CSV、XML），或通过 FEED_EXPORTERS 设置扩展自定义序列化格式。适用于配置爬虫输出导出时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "serialization"
  - "FEED_EXPORTERS"
triggers:
  - "需要将抓取结果导出为文件或流"
  - "内置格式不满足需求需自定义 exporter"
---

# Scrapy Feed 导出格式选择与扩展

根据目标数据格式选择 Scrapy 内置 feed exporter（JSON、JSON lines、CSV、XML），或通过 FEED_EXPORTERS 设置扩展自定义序列化格式。适用于配置爬虫输出导出时。

## Prompt

在配置 Scrapy 抓取结果的导出时，先确认目标序列化格式。若目标为 JSON、JSON lines、CSV 或 XML，直接选用对应的内置 Item exporter；若内置格式不满足需求，则通过 FEED_EXPORTERS 设置注册并启用自定义 exporter。仅处理序列化格式的选择与扩展，不涉及存储后端或条目过滤逻辑。

## Objective

为抓取数据选择或扩展正确的序列化导出格式
## Applicable Signals

- 需要将抓取结果导出为文件或流
- 内置格式不满足需求需自定义 exporter

## Contraindications

- 仅需内存中处理数据无需导出

## Intervention Moves

- 确认目标序列化格式
- 从内置格式（JSON、JSON lines、CSV、XML）中选择对应 exporter
- 内置格式不足时通过 FEED_EXPORTERS 设置扩展自定义 exporter

## Workflow Steps

- 确认导出目标格式需求
- 若为 JSON、JSON lines、CSV 或 XML，选用对应内置 Item exporter
- 若内置格式不满足，配置 FEED_EXPORTERS 注册自定义 exporter
- 确认最终使用的导出格式及配置

## Constraints

- 仅聚焦序列化格式选择与扩展，不涉及存储后端或条目过滤逻辑

## Cautions

- 自定义 exporter 需通过 FEED_EXPORTERS 设置正确注册后方可生效

## Output Contract

- 确定使用的导出格式及相应 FEED_EXPORTERS 配置

## Triggers

- 需要将抓取结果导出为文件或流
- 内置格式不满足需求需自定义 exporter
