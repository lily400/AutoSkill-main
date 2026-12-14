---
id: "f06ae83f-ec3d-5548-9014-a37e40030899"
name: "Scrapy errback 请求异常分类处理"
description: "在 Scrapy 请求中配置 errback 回调，捕获请求处理过程中抛出的异常，记录错误并按异常类型（如 HttpError、DNSLookupError、TimeoutError/TCPTimedOutError）做差异化处理。"
version: "0.1.0"
tags:
  - "scrapy"
  - "errback"
  - "异常处理"
  - "请求处理"
triggers:
  - "需要跟踪连接建立超时、DNS 错误等请求异常"
  - "需要对特定异常类型做差异化处理"
examples:
  - input: "需要在请求失败时记录并区分 DNS 错误与超时"
    output: "定义 errback(failure) 记录错误，并按 DNSLookupError、TimeoutError/TCPTimedOutError 分类处理，绑定到 Request"
    notes: "可同时捕获 HttpError"
---

# Scrapy errback 请求异常分类处理

在 Scrapy 请求中配置 errback 回调，捕获请求处理过程中抛出的异常，记录错误并按异常类型（如 HttpError、DNSLookupError、TimeoutError/TCPTimedOutError）做差异化处理。

## Prompt

为 Scrapy 请求编写 errback 回调：errback 接收一个 Failure 作为第一个参数，在请求处理抛出异常时被调用。在 errback 中记录错误，并按异常类型（如 HttpError、DNSLookupError、TimeoutError/TCPTimedOutError）做差异化处理；将 errback 绑定到 Request 上。

## Objective

通过 errback 捕获并分类处理请求处理异常
## Applicable Signals

- 需要跟踪连接建立超时、DNS 错误等请求异常
- 需要对特定异常类型做差异化处理

## Contraindications

- 仅需正常响应解析，无异常处理需求

## Intervention Moves

- 定义接收 Failure 作为第一个参数的 errback 函数
- 在 errback 中记录所有错误
- 按异常类型（HttpError、DNSLookupError、TimeoutError、TCPTimedOutError）分类处理
- 将 errback 绑定到对应 Request

## Workflow Steps

- 定义 errback 函数，第一个参数为 Failure
- 在 errback 中记录错误信息
- 按异常类型判断并做差异化处理
- 将 errback 绑定到 Request 上

## Constraints

- errback 的第一个参数必须是 Failure
- 异常分类需基于具体异常类型判断

## Cautions

- errback 仅在请求处理抛出异常时被调用，不处理正常响应

## Output Contract

- 一个接收 Failure 参数并按异常类型分类处理的 errback 函数

## Example Therapist Responses

### Example 1

- Client/Input: 需要在请求失败时记录并区分 DNS 错误与超时
- Therapist/Output: 定义 errback(failure) 记录错误，并按 DNSLookupError、TimeoutError/TCPTimedOutError 分类处理，绑定到 Request
- Notes: 可同时捕获 HttpError

## Triggers

- 需要跟踪连接建立超时、DNS 错误等请求异常
- 需要对特定异常类型做差异化处理

## Examples

### Example 1

Input:

  需要在请求失败时记录并区分 DNS 错误与超时

Output:

  定义 errback(failure) 记录错误，并按 DNSLookupError、TimeoutError/TCPTimedOutError 分类处理，绑定到 Request

Notes:

  可同时捕获 HttpError
