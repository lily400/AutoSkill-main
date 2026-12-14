---
id: "8ae9a829-08a1-5587-9b50-bfaec0856593"
name: "构造 Scrapy Request 对象"
description: "按参数规范构造一个合法的 Scrapy Request 实例：校验 URL、设置 method、meta、body、headers 等，并处理默认值与类型转换。适用于需要发起新请求或封装请求参数的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "api_usage"
  - "request_construction"
triggers:
  - "需要发起新的 HTTP 请求"
  - "需要设置请求头、body 或 meta"
  - "需要封装请求参数"
examples:
  - input: "需要以 POST 方式提交表单数据并携带自定义头"
    output: "构造 Request(url=..., method='POST', body=..., headers={...})，body 最终为 bytes，headers 支持单值或多值"
    notes: "headers 值为 None 时该头不发送"
---

# 构造 Scrapy Request 对象

按参数规范构造一个合法的 Scrapy Request 实例：校验 URL、设置 method、meta、body、headers 等，并处理默认值与类型转换。适用于需要发起新请求或封装请求参数的场景。

## Prompt

构造 Scrapy Request 时，按以下要点执行：
1. 提供 url（str）；若 URL 非法会抛出 ValueError，需在构造前校验或捕获。
2. 可选设置 callback（默认 None）、method（默认 'GET'）。
3. meta 传入 dict 时会被浅拷贝作为 Request.meta 初始值。
4. body 可为 bytes 或 str；若为 str 则按 encoding（默认 utf-8）编码为 bytes；未提供时存空 bytes；最终存储值始终为 bytes。
5. headers 为 dict，值可为字符串（单值）或列表（多值）；若某值为 None，则该 HTTP 头不会被发送。
6. 构造完成后确认实例参数完整、类型正确。

## Objective

正确构造一个合法的 Scrapy Request 对象
## Applicable Signals

- 需要发起新的 HTTP 请求
- 需要设置请求头、body 或 meta

## Contraindications

- 仅需解析响应内容
- URL 明显非法且无法修正

## Intervention Moves

- 校验 url 合法性，非法时处理 ValueError
- 按需设置 method，默认 'GET'
- 传入 meta dict（会被浅拷贝）
- 将 body 规范为 bytes（str 按 encoding 编码，默认 utf-8）
- 设置 headers，支持单值字符串与多值列表，None 值表示不发送该头

## Workflow Steps

- 确认 url 为合法字符串，否则处理 ValueError
- 设置 method（默认 'GET'）与可选 callback
- 按需传入 meta dict（浅拷贝）
- 按需传入 body，确保最终为 bytes
- 按需设置 headers，处理单值/多值及 None 值
- 核对实例参数完整、类型正确

## Constraints

- url 非法会抛出 ValueError
- body 最终存储值始终为 bytes，不会为 str 或 None
- meta 传入的 dict 会被浅拷贝
- headers 值为 None 时该头不发送

## Cautions

- URL 非法时需在构造前校验或捕获异常
- body 为 str 时依赖 encoding 参数（默认 utf-8）

## Output Contract

- 一个参数完整、类型正确的 Request 实例

## Example Therapist Responses

### Example 1

- Client/Input: 需要以 POST 方式提交表单数据并携带自定义头
- Therapist/Output: 构造 Request(url=..., method='POST', body=..., headers={...})，body 最终为 bytes，headers 支持单值或多值
- Notes: headers 值为 None 时该头不发送

## Triggers

- 需要发起新的 HTTP 请求
- 需要设置请求头、body 或 meta
- 需要封装请求参数

## Examples

### Example 1

Input:

  需要以 POST 方式提交表单数据并携带自定义头

Output:

  构造 Request(url=..., method='POST', body=..., headers={...})，body 最终为 bytes，headers 支持单值或多值

Notes:

  headers 值为 None 时该头不发送
