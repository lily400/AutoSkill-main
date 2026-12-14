---
id: "ea160d5f-1ae3-5382-b8f3-b68743d5cdda"
name: "Scrapy 请求指纹配置参考"
description: "说明 Scrapy 请求指纹的配置入口（REQUEST_FINGERPRINTER_CLASS）与自定义请求指纹器需遵守的限制，用于需要定制去重指纹逻辑或了解指纹器配置约束的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "fingerprint"
  - "deduplication"
  - "configuration"
triggers:
  - "需要自定义请求指纹生成方式"
  - "需要了解 REQUEST_FINGERPRINTER_CLASS 配置入口"
  - "需要确认自定义请求指纹器需满足的限制条件"
---

# Scrapy 请求指纹配置参考

说明 Scrapy 请求指纹的配置入口（REQUEST_FINGERPRINTER_CLASS）与自定义请求指纹器需遵守的限制，用于需要定制去重指纹逻辑或了解指纹器配置约束的场景。

## Prompt

当调用方需要定制 Scrapy 请求去重指纹逻辑，或需要确认指纹器配置入口与自定义实现约束时，提供参考性说明：指出通过 REQUEST_FINGERPRINTER_CLASS 指定指纹器类，说明自定义指纹器需遵守请求指纹限制，并提示指纹用于请求去重判定。仅作配置与约束参考，不替代单请求级去重开关（dont_filter）的操作指导。

## Objective

说明请求指纹的配置入口与自定义约束
## Applicable Signals

- 调用方提出定制去重指纹逻辑的需求
- 调用方询问指纹器类的配置方式
- 调用方需要核对自定义指纹器是否满足限制

## Contraindications

- 仅需单请求去重开关控制（dont_filter）
- 不涉及去重指纹定制
- 需要具体代码实现而非配置与约束说明

## Intervention Moves

- 指出 REQUEST_FINGERPRINTER_CLASS 为指纹器类的配置入口
- 说明自定义指纹器需遵守请求指纹限制
- 区分指纹器配置与单请求去重开关的职责边界

## Workflow Steps

- 确认调用方目标是定制指纹逻辑还是仅了解配置入口
- 说明通过 REQUEST_FINGERPRINTER_CLASS 指定自定义指纹器类
- 提示自定义指纹器需遵守请求指纹限制
- 将单请求级去重开关交由相应操作技能处理

## Constraints

- 仅提供配置入口与约束说明，不臆造未在来源中出现的实现细节
- 不将指纹器配置与单请求去重开关混为一谈

## Cautions

- 自定义指纹器若违反请求指纹限制可能导致去重行为异常
- 指纹逻辑变更会影响去重判定，需谨慎评估

## Output Contract

- 明确指纹器配置项（REQUEST_FINGERPRINTER_CLASS）与自定义实现需满足的限制条件。

## Triggers

- 需要自定义请求指纹生成方式
- 需要了解 REQUEST_FINGERPRINTER_CLASS 配置入口
- 需要确认自定义请求指纹器需满足的限制条件
