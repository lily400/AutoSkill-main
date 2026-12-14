---
id: "e32b25df-5f0d-5611-8246-176f080a2a53"
name: "Scrapy 请求指纹计算"
description: "通过 REQUEST_FINGERPRINTER_CLASS 或自定义 fingerprinter 为请求生成用于去重的稳定指纹，适用于默认指纹不满足去重需求、需要自定义去重键的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "fingerprint"
  - "deduplication"
  - "request"
triggers:
  - "需要自定义请求去重逻辑"
  - "默认指纹不满足去重需求"
  - "需要为请求生成稳定去重键"
---

# Scrapy 请求指纹计算

通过 REQUEST_FINGERPRINTER_CLASS 或自定义 fingerprinter 为请求生成用于去重的稳定指纹，适用于默认指纹不满足去重需求、需要自定义去重键的场景。

## Prompt

当默认请求指纹无法满足去重需求时，配置 REQUEST_FINGERPRINTER_CLASS 或编写自定义 fingerprinter 类，为请求生成稳定、可用于去重的指纹。执行时：1) 确认确实需要自定义去重键；2) 选择或编写 fingerprinter 类，实现从请求生成指纹的逻辑；3) 通过 REQUEST_FINGERPRINTER_CLASS 配置启用；4) 遵守请求指纹限制，确保指纹稳定且可复现。

## Objective

为请求生成可用于去重的稳定指纹
## Applicable Signals

- 默认指纹无法区分或误合并请求
- 需要基于自定义字段去重

## Contraindications

- 无需去重
- 默认指纹已满足需求

## Intervention Moves

- 配置 REQUEST_FINGERPRINTER_CLASS 指定 fingerprinter 类
- 编写自定义 fingerprinter 类实现指纹生成逻辑
- 遵守请求指纹限制以保证指纹稳定可复现

## Workflow Steps

- 确认默认指纹不满足去重需求
- 选择或编写 fingerprinter 类
- 通过 REQUEST_FINGERPRINTER_CLASS 启用
- 验证指纹稳定且符合指纹限制

## Constraints

- 必须遵守请求指纹限制
- 指纹需稳定可复现

## Cautions

- 自定义指纹不当可能导致误去重或去重失效

## Output Contract

- 可配置的 fingerprinter 类或生成的请求指纹

## Triggers

- 需要自定义请求去重逻辑
- 默认指纹不满足去重需求
- 需要为请求生成稳定去重键
