---
id: "dca41ed8-7232-5306-8dc5-469fc3527f16"
name: "Scrapy 请求回调参数传递与 errback 异常处理"
description: "在构造 Scrapy Request 时通过 callback/errback 与 cb_kwargs 把上下文数据传递到后续回调，并在 errback 中读取失败信息。适用于需要跨请求阶段携带参数或处理下载异常的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "callback"
  - "errback"
  - "cb_kwargs"
triggers:
  - "需要在第二个回调中接收前一阶段的数据"
  - "需要捕获并处理请求处理中的异常"
  - "需要在请求链中携带上下文参数"
examples:
  - input: "需要在第二个回调中记录前一阶段访问的 URL"
    output: "scrapy.Request(\"http://www.example.com/index.html\", callback=self.parse_page2, cb_kwargs=dict(main_url=response.url))"
    notes: "通过 cb_kwargs 把前一阶段数据传入后续回调"
---

# Scrapy 请求回调参数传递与 errback 异常处理

在构造 Scrapy Request 时通过 callback/errback 与 cb_kwargs 把上下文数据传递到后续回调，并在 errback 中读取失败信息。适用于需要跨请求阶段携带参数或处理下载异常的场景。

## Prompt

在构造 Request 时，明确指定 callback 与 errback，并通过 cb_kwargs 传入需要在后续回调中使用的上下文数据。回调函数以 Response 作为第一个参数，cb_kwargs 中的键会作为额外关键字参数传入。可在构造后继续向 request.cb_kwargs 追加参数。errback 用于捕获请求处理中的异常并读取失败信息。若请求不需要任何回调，可使用 NO_CALLBACK 明确表示。

## Objective

在请求链中正确传递回调参数并处理异常回调
## Applicable Signals

- 需要在第二个回调中接收前一阶段的数据
- 需要捕获并处理请求处理中的异常

## Contraindications

- 请求不需要任何回调处理
- 仅需静态抓取无后续阶段

## Intervention Moves

- 在 Request 中指定 callback 指向下一阶段处理函数
- 通过 cb_kwargs 传入需要在后续回调中使用的上下文数据
- 在构造后向 request.cb_kwargs 追加额外参数
- 为请求指定 errback 以捕获并处理异常
- 当请求不需要回调时使用 NO_CALLBACK

## Workflow Steps

- 确定当前请求的后续处理函数并设为 callback
- 收集需要在后续回调中使用的上下文数据
- 通过 cb_kwargs 传入这些数据，必要时在构造后追加到 request.cb_kwargs
- 为可能失败的请求指定 errback 处理函数
- 在回调函数中以 Response 为第一个参数接收，并通过 cb_kwargs 键读取额外参数

## Constraints

- 回调函数以 Response 对象作为第一个参数
- cb_kwargs 中的键会作为额外关键字参数传入回调
- errback 用于捕获请求处理中的异常

## Cautions

- 若请求不需要任何回调，应使用 NO_CALLBACK 明确表示，避免误触发回调

## Output Contract

- 带有正确 cb_kwargs 与 errback 的 Request 对象及可复用的回调函数

## Example Therapist Responses

### Example 1

- Client/Input: 需要在第二个回调中记录前一阶段访问的 URL
- Therapist/Output: scrapy.Request("http://www.example.com/index.html", callback=self.parse_page2, cb_kwargs=dict(main_url=response.url))
- Notes: 通过 cb_kwargs 把前一阶段数据传入后续回调

## Triggers

- 需要在第二个回调中接收前一阶段的数据
- 需要捕获并处理请求处理中的异常
- 需要在请求链中携带上下文参数

## Examples

### Example 1

Input:

  需要在第二个回调中记录前一阶段访问的 URL

Output:

  scrapy.Request("http://www.example.com/index.html", callback=self.parse_page2, cb_kwargs=dict(main_url=response.url))

Notes:

  通过 cb_kwargs 把前一阶段数据传入后续回调
