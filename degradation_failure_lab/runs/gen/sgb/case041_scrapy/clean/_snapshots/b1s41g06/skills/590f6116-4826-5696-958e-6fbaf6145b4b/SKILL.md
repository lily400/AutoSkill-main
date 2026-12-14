---
id: "590f6116-4826-5696-958e-6fbaf6145b4b"
name: "通过 cb_kwargs 向回调与 errback 传递数据"
description: "在构造 scrapy.Request 时使用 cb_kwargs 携带上下文参数，回调函数按同名参数接收，errback 通过 Failure.request.cb_kwargs 读取同一数据以继续处理。适用于需要在成功与失败路径之间共享请求上下文的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "cb_kwargs"
  - "errback"
  - "callback"
triggers:
  - "回调需要额外上下文参数"
  - "errback 需要访问回调参数以继续处理"
  - "需要在成功与失败路径间共享请求上下文"
examples:
  - input: "需要在回调中携带 main_url 并在 errback 中读取"
    output: "request = scrapy.Request(\"http://www.example.com/index.html\", callback=self.parse_page2, errback=self.errback_page2, cb_kwargs=dict(main_url=response.url)); def parse_page2(self, response, main_url): pass; def errback_page2(self, failure): yield dict(main_url=failure.request.cb_kwargs[\"main_url\"])"
    notes: "callback 参数名与 cb_kwargs 键名一致，errback 通过 failure.request.cb_kwargs 读取"
---

# 通过 cb_kwargs 向回调与 errback 传递数据

在构造 scrapy.Request 时使用 cb_kwargs 携带上下文参数，回调函数按同名参数接收，errback 通过 Failure.request.cb_kwargs 读取同一数据以继续处理。适用于需要在成功与失败路径之间共享请求上下文的场景。

## Prompt

当回调需要额外上下文参数，或 errback 需要访问回调参数以继续处理时，使用本技能：
1. 在构造 scrapy.Request 时通过 cb_kwargs=dict(...) 传入需要共享的上下文数据。
2. 在 callback 函数签名中声明与 cb_kwargs 键名一致的参数，直接接收该数据。
3. 在 errback 中通过 failure.request.cb_kwargs["<key>"] 读取同一份上下文数据，用于失败路径的后续处理。
4. 确保 cb_kwargs 的键名在 callback 与 errback 中保持一致，避免键名不匹配导致读取失败。
仅做数据传递，不涉及异常类型分派或请求指纹定制。

## Objective

在回调与 errback 之间共享请求上下文数据
## Applicable Signals

- 回调函数需要接收请求之外的上下文参数
- errback 需要基于回调参数继续处理失败请求

## Contraindications

- 无需跨回调/errback 共享数据时
- 仅需按异常类型分派处理时（应使用 failure.check 而非 cb_kwargs）

## Intervention Moves

- 在 scrapy.Request 中设置 cb_kwargs=dict(...)
- 在 callback 签名中声明与 cb_kwargs 键名一致的参数
- 在 errback 中通过 failure.request.cb_kwargs["<key>"] 读取上下文

## Workflow Steps

- 确定需要在成功与失败路径间共享的上下文数据
- 构造 scrapy.Request 时通过 cb_kwargs 传入该数据
- 在 callback 函数签名中声明对应参数并接收
- 在 errback 中通过 failure.request.cb_kwargs 读取同一数据并处理

## Constraints

- cb_kwargs 的键名必须在 callback 参数与 errback 读取处保持一致
- errback 中通过 failure.request.cb_kwargs 访问，而非直接访问 request 对象

## Cautions

- 键名不一致会导致 errback 读取失败
- cb_kwargs 仅用于数据传递，不替代异常类型判断

## Output Contract

- 带 cb_kwargs 的 Request 及在回调与 errback 中正确读取参数的函数

## Example Therapist Responses

### Example 1

- Client/Input: 需要在回调中携带 main_url 并在 errback 中读取
- Therapist/Output: request = scrapy.Request("http://www.example.com/index.html", callback=self.parse_page2, errback=self.errback_page2, cb_kwargs=dict(main_url=response.url)); def parse_page2(self, response, main_url): pass; def errback_page2(self, failure): yield dict(main_url=failure.request.cb_kwargs["main_url"])
- Notes: callback 参数名与 cb_kwargs 键名一致，errback 通过 failure.request.cb_kwargs 读取

## Triggers

- 回调需要额外上下文参数
- errback 需要访问回调参数以继续处理
- 需要在成功与失败路径间共享请求上下文

## Examples

### Example 1

Input:

  需要在回调中携带 main_url 并在 errback 中读取

Output:

  request = scrapy.Request("http://www.example.com/index.html", callback=self.parse_page2, errback=self.errback_page2, cb_kwargs=dict(main_url=response.url)); def parse_page2(self, response, main_url): pass; def errback_page2(self, failure): yield dict(main_url=failure.request.cb_kwargs["main_url"])

Notes:

  callback 参数名与 cb_kwargs 键名一致，errback 通过 failure.request.cb_kwargs 读取
