---
id: "ca58b335-1c3f-511d-9a26-e575983eed9d"
name: "自定义请求指纹器"
description: "当默认请求指纹器无法满足项目的去重/比较语义时，实现并配置 REQUEST_FINGERPRINTER_CLASS 自定义指纹器，按项目需要定义请求唯一标识的生成与比较方式（如 URL 大小写、片段、查询参数、请求头）。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request-fingerprint"
  - "deduplication"
  - "REQUEST_FINGERPRINTER_CLASS"
triggers:
  - "默认指纹器无法满足比较需求"
  - "需要控制 URL 大小写、片段、查询参数或请求头参与指纹"
---

# 自定义请求指纹器

当默认请求指纹器无法满足项目的去重/比较语义时，实现并配置 REQUEST_FINGERPRINTER_CLASS 自定义指纹器，按项目需要定义请求唯一标识的生成与比较方式（如 URL 大小写、片段、查询参数、请求头）。

## Prompt

在确认默认指纹器不满足需求后，实现自定义请求指纹器类，并通过 REQUEST_FINGERPRINTER_CLASS 配置启用。先明确需要参与比较的请求要素（URL 大小写、URL 片段、查询参数、请求头等），再据此生成稳定的请求唯一标识，最后在配置中指向该实现并验证去重行为符合预期。

## Objective

按项目需求定制请求指纹生成与比较规则
## Applicable Signals

- 默认指纹器无法满足比较需求
- 需要控制 URL 大小写、片段、查询参数或请求头参与指纹

## Contraindications

- 默认指纹器已满足大多数项目需求时

## Intervention Moves

- 明确需要参与比较的请求要素
- 实现自定义请求指纹器类
- 通过 REQUEST_FINGERPRINTER_CLASS 配置启用
- 验证去重/比较行为符合预期

## Workflow Steps

- 确认默认指纹器确实无法满足项目的比较需求
- 确定需要参与指纹的请求要素（URL 大小写、片段、查询参数、请求头等）
- 实现自定义请求指纹器类，生成稳定的请求唯一标识
- 在配置中设置 REQUEST_FINGERPRINTER_CLASS 指向该实现
- 验证去重与比较语义符合预期

## Constraints

- 仅在默认指纹器不满足需求时使用
- 指纹生成方式需与项目实际的比较语义一致

## Cautions

- 不存在通用的请求唯一标识生成方式，不同场景需要不同的比较方式

## Output Contract

- 配置 REQUEST_FINGERPRINTER_CLASS 的自定义指纹器实现，且去重/比较行为符合项目预期

## Triggers

- 默认指纹器无法满足比较需求
- 需要控制 URL 大小写、片段、查询参数或请求头参与指纹
