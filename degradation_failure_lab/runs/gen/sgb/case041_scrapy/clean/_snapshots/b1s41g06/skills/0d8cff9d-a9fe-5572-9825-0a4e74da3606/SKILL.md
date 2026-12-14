---
id: "0d8cff9d-a9fe-5572-9825-0a4e74da3606"
name: "Scrapy 请求错误回调处理"
description: "在发起 Request 时配置 errback，并在 errback 中按异常类型（HttpError、DNSLookupError、TimeoutError/TCPTimedOutError）分支记录日志或做特殊处理，适用于需要区分请求失败原因并做针对性响应的爬虫。"
version: "0.1.0"
tags:
  - "scrapy"
  - "errback"
  - "异常分派"
  - "请求错误处理"
triggers:
  - "需要区分 HTTP 错误、DNS 错误、超时等不同失败原因"
  - "希望在请求失败时记录或做特殊处理"
  - "为 Request 配置 callback 时需同时提供失败处理"
examples:
  - input: "需要区分 HTTP 错误、DNS 错误与超时的请求失败处理"
    output: "Request 配置 callback 与 errback；errback 中先记录 repr(failure)，再用 failure.check(HttpError) 记录 failure.value.response.url，用 failure.check(DNSLookupError) 与 failure.check(TimeoutError, TCPTimedOutError) 记录 failure.request.url"
    notes: "按异常类型分派记录"
---

# Scrapy 请求错误回调处理

在发起 Request 时配置 errback，并在 errback 中按异常类型（HttpError、DNSLookupError、TimeoutError/TCPTimedOutError）分支记录日志或做特殊处理，适用于需要区分请求失败原因并做针对性响应的爬虫。

## Prompt

当需要为 Scrapy 请求失败提供按异常类型分派的处理逻辑时使用本技能。步骤：1) 在构造 scrapy.Request 时同时指定 callback 与 errback；2) 在 errback 函数中先整体记录 failure（如 self.logger.error(repr(failure))）；3) 使用 failure.check(...) 按异常类型分支：HttpError 时通过 failure.value.response 获取非 200 响应并记录其 URL，DNSLookupError 与 TimeoutError/TCPTimedOutError 时通过 failure.request 获取原始请求并记录其 URL；4) 如需在 errback 中访问回调参数，使用 failure.request.cb_kwargs。仅在需要区分失败原因时使用；若只需默认失败日志则不必自定义 errback。

## Objective

为请求失败提供按异常类型分派的错误处理逻辑
## Applicable Signals

- 需要区分 HTTP 错误、DNS 错误、超时等不同失败原因
- 希望在请求失败时记录或做特殊处理
- Request 已配置 callback 但缺少失败处理

## Contraindications

- 仅需默认失败日志、无需区分异常类型时
- 请求未配置 callback 而无需失败分派时

## Intervention Moves

- 在 scrapy.Request 中同时指定 callback 与 errback
- 在 errback 中先整体记录 failure
- 使用 failure.check(HttpError) 分支并通过 failure.value.response 获取非 200 响应
- 使用 failure.check(DNSLookupError) 分支并通过 failure.request 获取原始请求
- 使用 failure.check(TimeoutError, TCPTimedOutError) 分支并记录原始请求 URL
- 通过 failure.request.cb_kwargs 在 errback 中访问回调参数

## Workflow Steps

- 在 start 或回调中构造 scrapy.Request，指定 callback 与 errback
- 编写 errback 函数，先记录 repr(failure)
- 按 failure.check 分支处理 HttpError、DNSLookupError、TimeoutError/TCPTimedOutError
- 在分支中从 failure.value.response 或 failure.request 提取上下文并记录
- 如需回调参数，从 failure.request.cb_kwargs 读取

## Constraints

- errback 必须与 Request 的 callback 配套配置
- 异常类型判断应使用 failure.check 而非直接类型比较
- HttpError 分支通过 failure.value.response 获取响应，其他分支通过 failure.request 获取请求

## Cautions

- 不同异常类型可获取的上下文不同，需分别处理
- 仅需默认日志时自定义 errback 属过度设计

## Output Contract

- 带 errback 的 Request 及按 failure.check 分支处理的 errback 函数

## Example Therapist Responses

### Example 1

- Client/Input: 需要区分 HTTP 错误、DNS 错误与超时的请求失败处理
- Therapist/Output: Request 配置 callback 与 errback；errback 中先记录 repr(failure)，再用 failure.check(HttpError) 记录 failure.value.response.url，用 failure.check(DNSLookupError) 与 failure.check(TimeoutError, TCPTimedOutError) 记录 failure.request.url
- Notes: 按异常类型分派记录

## Triggers

- 需要区分 HTTP 错误、DNS 错误、超时等不同失败原因
- 希望在请求失败时记录或做特殊处理
- 为 Request 配置 callback 时需同时提供失败处理

## Examples

### Example 1

Input:

  需要区分 HTTP 错误、DNS 错误与超时的请求失败处理

Output:

  Request 配置 callback 与 errback；errback 中先记录 repr(failure)，再用 failure.check(HttpError) 记录 failure.value.response.url，用 failure.check(DNSLookupError) 与 failure.check(TimeoutError, TCPTimedOutError) 记录 failure.request.url

Notes:

  按异常类型分派记录
