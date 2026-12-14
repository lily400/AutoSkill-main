---
id: "1d0535de-672e-5074-94d5-381e72fd9e38"
name: "Scrapy 自定义请求指纹器配置"
description: "当默认请求去重策略不满足需求时，通过 REQUEST_FINGERPRINTER_CLASS 配置或编写自定义请求指纹器，控制请求唯一性判定与去重逻辑。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "fingerprinter"
  - "deduplication"
triggers:
  - "默认指纹策略不满足去重需求"
  - "需要自定义请求唯一性判定"
---

# Scrapy 自定义请求指纹器配置

当默认请求去重策略不满足需求时，通过 REQUEST_FINGERPRINTER_CLASS 配置或编写自定义请求指纹器，控制请求唯一性判定与去重逻辑。

## Prompt

当默认去重行为无法满足需求时，配置或实现自定义请求指纹器：先确认默认指纹策略确实不适用，再选择通过 REQUEST_FINGERPRINTER_CLASS 指定指纹器类或编写自定义指纹器，最后验证去重按自定义规则执行。若仅需临时跳过单个请求去重，应使用 dont_filter 而非自定义指纹器。

## Objective

配置或实现自定义请求指纹器以控制去重
## Applicable Signals

- 默认指纹策略不满足去重需求
- 需要自定义请求唯一性判定

## Contraindications

- 默认去重行为已满足需求
- 仅需临时跳过单个请求去重（应使用 dont_filter）

## Intervention Moves

- 确认默认去重行为不满足需求
- 通过 REQUEST_FINGERPRINTER_CLASS 指定指纹器类
- 编写自定义请求指纹器实现唯一性判定
- 验证去重按自定义规则执行

## Workflow Steps

- 确认默认指纹策略确实不满足去重需求
- 选择配置 REQUEST_FINGERPRINTER_CLASS 或编写自定义指纹器类
- 实现自定义请求唯一性判定逻辑
- 验证请求去重按自定义规则执行

## Constraints

- 仅在默认去重行为不满足需求时使用
- 临时跳过单个请求去重应使用 dont_filter 而非自定义指纹器

## Cautions

- 自定义指纹器需遵守请求指纹限制

## Output Contract

- 配置生效的指纹器类，请求去重按自定义规则执行

## Triggers

- 默认指纹策略不满足去重需求
- 需要自定义请求唯一性判定
