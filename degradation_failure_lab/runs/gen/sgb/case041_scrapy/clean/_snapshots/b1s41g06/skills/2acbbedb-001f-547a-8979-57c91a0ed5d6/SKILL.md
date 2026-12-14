---
id: "2acbbedb-001f-547a-8979-57c91a0ed5d6"
name: "Request errback 异常捕获与处理"
description: "为 Scrapy Request 绑定 errback 回调，在请求处理失败（抛出异常）时接收 Failure 对象并执行自定义失败处理逻辑，可在 errback 中通过 request.meta 读取上下文数据。适用于需要容错与失败分支处理的爬取流程。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "errback"
  - "错误处理"
  - "容错"
triggers:
  - "请求可能失败需要自定义失败处理"
  - "需要在失败时读取 request.meta 中的上下文数据"
  - "需要区分正常 callback 流程与失败分支"
examples:
  - input: "构造一个可能失败的 Request，需要失败时记录上下文"
    output: "Request(url, callback=parse, errback=handle_error, meta={'item_id': ...})，失败时 handle_error 接收 Failure 并读取 meta"
    notes: "errback 中通过 request.meta 访问附加数据"
---

# Request errback 异常捕获与处理

为 Scrapy Request 绑定 errback 回调，在请求处理失败（抛出异常）时接收 Failure 对象并执行自定义失败处理逻辑，可在 errback 中通过 request.meta 读取上下文数据。适用于需要容错与失败分支处理的爬取流程。

## Prompt

当某个请求可能失败且需要自定义失败处理时，为该 Request 指定 errback 回调。在 errback 中接收 Failure 对象，检查异常类型并执行相应处理（记录、重试、降级或产出失败项）；如需上下文信息，从 request.meta 中读取此前附加的数据。若失败无需特殊处理、依赖默认重试即可，则不要绑定 errback。

## Objective

为请求配置失败回调并处理异常
## Applicable Signals

- 请求可能失败需要自定义失败处理
- 需要在失败时读取 meta 中的上下文数据

## Contraindications

- 失败无需特殊处理，依赖默认重试即可

## Intervention Moves

- 在构造 Request 时传入 errback 参数绑定失败回调
- 在 errback 中接收 Failure 对象并判断异常类型
- 从 request.meta 读取附加的上下文数据用于失败处理
- 根据失败情况执行记录、重试或降级处理

## Workflow Steps

- 判断该请求是否需要自定义失败处理
- 构造 Request 时通过 errback 参数绑定失败回调函数
- 在 errback 中接收 Failure 对象并检查异常
- 从 request.meta 读取所需上下文数据
- 执行相应失败处理逻辑并返回或产出结果

## Constraints

- errback 仅在请求处理抛出异常时触发，正常流程仍走 callback
- errback 接收的是 Failure 对象而非 Response

## Cautions

- 不要为无需特殊处理的请求额外绑定 errback，避免与默认重试逻辑重复

## Output Contract

- 绑定 errback 的 Request，失败时触发处理逻辑

## Example Therapist Responses

### Example 1

- Client/Input: 构造一个可能失败的 Request，需要失败时记录上下文
- Therapist/Output: Request(url, callback=parse, errback=handle_error, meta={'item_id': ...})，失败时 handle_error 接收 Failure 并读取 meta
- Notes: errback 中通过 request.meta 访问附加数据

## Triggers

- 请求可能失败需要自定义失败处理
- 需要在失败时读取 request.meta 中的上下文数据
- 需要区分正常 callback 流程与失败分支

## Examples

### Example 1

Input:

  构造一个可能失败的 Request，需要失败时记录上下文

Output:

  Request(url, callback=parse, errback=handle_error, meta={'item_id': ...})，失败时 handle_error 接收 Failure 并读取 meta

Notes:

  errback 中通过 request.meta 访问附加数据
