---
id: "09e99498-1824-569e-a444-c9e29982bf96"
name: "通过回调与 errback 处理请求结果"
description: "为 Scrapy Request 挂接 callback 处理成功响应、errback 捕获处理异常，并在回调之间通过 meta 传递附加数据。适用于需要串联请求流程与错误处理的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "callback"
  - "errback"
  - "meta"
triggers:
  - "需要处理请求成功后的响应"
  - "需要捕获请求处理异常"
  - "需要在多个回调之间传递上下文数据"
examples:
  - input: "需要抓取详情页并在失败时记录错误"
    output: "Request(url, callback=self.parse_detail, errback=self.err_handler, meta={'item': item})"
    notes: "在回调中通过 response.request.meta 读取 item"
---

# 通过回调与 errback 处理请求结果

为 Scrapy Request 挂接 callback 处理成功响应、errback 捕获处理异常，并在回调之间通过 meta 传递附加数据。适用于需要串联请求流程与错误处理的场景。

## Prompt

在构造或修改 Scrapy Request 时，明确指定 callback 用于处理成功响应，必要时指定 errback 用于捕获请求处理过程中的异常；如需在回调之间传递上下文数据，使用 meta 携带并在回调中读取。确保 callback/errback 可调用且签名能接收 Response 或 Failure。

## Objective

正确挂接成功回调与异常回调并传递上下文数据
## Applicable Signals

- Request 需要后续响应处理逻辑
- 请求处理可能抛出异常需要兜底
- 回调之间需要共享上下文数据

## Contraindications

- 无需后续处理逻辑的请求
- 仅需构造请求参数而不涉及结果处理

## Intervention Moves

- 为 Request 指定 callback 处理成功响应
- 为 Request 指定 errback 捕获处理异常
- 通过 meta 在回调间传递附加数据并在回调中读取

## Workflow Steps

- 确定成功响应的处理函数并作为 callback 传入 Request
- 确定异常处理函数并作为 errback 传入 Request
- 将需要在回调间传递的数据放入 meta
- 在 callback/errback 中从 response.request.meta 或 failure.request.meta 读取附加数据

## Constraints

- callback 与 errback 必须为可调用对象
- meta 传入的 dict 会被浅拷贝

## Cautions

- errback 接收的是 Failure 对象而非 Response
- 浅拷贝意味着嵌套可变对象仍共享引用

## Output Contract

- 绑定 callback/errback 且能传递附加数据的 Request

## Example Therapist Responses

### Example 1

- Client/Input: 需要抓取详情页并在失败时记录错误
- Therapist/Output: Request(url, callback=self.parse_detail, errback=self.err_handler, meta={'item': item})
- Notes: 在回调中通过 response.request.meta 读取 item

## Triggers

- 需要处理请求成功后的响应
- 需要捕获请求处理异常
- 需要在多个回调之间传递上下文数据

## Examples

### Example 1

Input:

  需要抓取详情页并在失败时记录错误

Output:

  Request(url, callback=self.parse_detail, errback=self.err_handler, meta={'item': item})

Notes:

  在回调中通过 response.request.meta 读取 item
