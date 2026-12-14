---
id: "9316d2fa-b9df-50e6-876a-5482d8fcb203"
name: "Request.meta 特殊键配置"
description: "通过 Request.meta 设置 bindaddress、download_timeout、download_latency、download_fail_on_dataloss、max_retry_times 等特殊键，按请求粒度控制网络绑定、超时、重试与数据丢失行为。适用于需要为单个请求调整下载行为的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "meta"
  - "download-behavior"
  - "knowledge_reference"
triggers:
  - "需要为单个请求设置超时或重试次数"
  - "需要指定出口绑定地址或数据丢失策略"
  - "需要按请求粒度覆盖全局下载行为"
---

# Request.meta 特殊键配置

通过 Request.meta 设置 bindaddress、download_timeout、download_latency、download_fail_on_dataloss、max_retry_times 等特殊键，按请求粒度控制网络绑定、超时、重试与数据丢失行为。适用于需要为单个请求调整下载行为的场景。

## Prompt

当需要按请求粒度调整下载行为时，参考 Request.meta 特殊键的语义，为 Request 对象设置对应的 meta 键：bindaddress 指定出口绑定地址，download_timeout 指定下载超时，download_latency 为只读的下载耗时信息，download_fail_on_dataloss 控制数据丢失时是否失败，max_retry_times 指定该请求的最大重试次数。仅设置与需求相关的键，避免覆盖全局配置即可满足的场景。

## Objective

按请求粒度配置下载行为参数
## Applicable Signals

- 单个请求需要独立的超时设置
- 单个请求需要独立的重试次数
- 需要指定出口绑定地址
- 需要控制数据丢失时的失败行为

## Contraindications

- 全局统一配置即可满足需求时无需逐请求设置

## Intervention Moves

- 在 Request.meta 中设置 download_timeout 控制超时
- 在 Request.meta 中设置 max_retry_times 控制重试次数
- 在 Request.meta 中设置 bindaddress 指定出口绑定地址
- 在 Request.meta 中设置 download_fail_on_dataloss 控制数据丢失行为
- 读取 download_latency 获取下载耗时信息

## Workflow Steps

- 确认需要按请求粒度调整的下载行为参数
- 在构造 Request 时于 meta 中设置对应特殊键
- 避免设置与需求无关的键，保持与全局配置一致
- 验证生成的 Request 对象携带正确的 meta 特殊键

## Constraints

- 仅设置与需求相关的 meta 键
- download_latency 为下载过程产生的信息，不作为输入配置

## Cautions

- 逐请求覆盖全局配置可能增加维护复杂度，仅在确有需要时使用

## Output Contract

- 带有正确 meta 特殊键的 Request 对象

## Triggers

- 需要为单个请求设置超时或重试次数
- 需要指定出口绑定地址或数据丢失策略
- 需要按请求粒度覆盖全局下载行为
