---
id: "25f6e9ef-9fbd-5b7c-af33-002e84eee9c4"
name: "配置请求指纹与 meta 特殊键"
description: "参考性知识资产：说明如何通过 REQUEST_FINGERPRINTER_CLASS 或自定义指纹器生成请求指纹，以及如何使用 Request.meta 特殊键（如 download_timeout、max_retry_times 等）控制下载行为。适用于去重与下载策略配置场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "fingerprint"
  - "meta"
  - "configuration"
triggers:
  - "需要自定义请求去重指纹"
  - "需要调整下载超时或重试次数"
  - "需要了解 Request.meta 特殊键的用途"
---

# 配置请求指纹与 meta 特殊键

参考性知识资产：说明如何通过 REQUEST_FINGERPRINTER_CLASS 或自定义指纹器生成请求指纹，以及如何使用 Request.meta 特殊键（如 download_timeout、max_retry_times 等）控制下载行为。适用于去重与下载策略配置场景。

## Prompt

当调用方需要自定义请求去重指纹，或需要调整下载超时、重试次数等下载行为时，提供配置参考：说明 REQUEST_FINGERPRINTER_CLASS 的作用与自定义指纹器的写法要点，并列出 Request.meta 特殊键的用途与设置方式。仅提供配置层面的参考与检查清单，不替代请求构造或回调处理逻辑。

## Objective

正确配置请求指纹与 meta 特殊键
## Applicable Signals

- 默认去重指纹不满足需求
- 需要按下载策略调整超时或重试
- 需要为请求设置 meta 特殊键

## Contraindications

- 默认去重与下载行为已满足需求
- 需要构造请求对象或处理回调逻辑（应使用请求构造相关技能）

## Intervention Moves

- 说明 REQUEST_FINGERPRINTER_CLASS 的配置位置与作用
- 说明自定义请求指纹器的编写要点
- 列出 Request.meta 特殊键（如 download_timeout、max_retry_times）的用途与设置方式

## Workflow Steps

- 确认当前去重指纹或下载行为是否不满足需求
- 选择通过 REQUEST_FINGERPRINTER_CLASS 指定指纹器或编写自定义指纹器
- 在 Request.meta 中设置所需特殊键（如 download_timeout、max_retry_times）
- 核对配置结果是否符合预期去重与下载行为

## Constraints

- 仅提供配置参考，不替代请求构造与回调处理
- 自定义指纹器需遵循框架对请求指纹的限制

## Cautions

- 修改指纹器会影响去重行为，需确认不会导致重复抓取或误去重
- meta 特殊键设置不当可能改变下载超时或重试策略

## Output Contract

- 符合预期的指纹配置与 meta 键设置说明及检查清单

## Triggers

- 需要自定义请求去重指纹
- 需要调整下载超时或重试次数
- 需要了解 Request.meta 特殊键的用途
