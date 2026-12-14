---
id: "50f2bfca-961a-53f9-9bd5-bb98580ec953"
name: "Scrapy 回调附加数据传递"
description: "通过 Request 的 cb_kwargs 向回调函数传递 response 之外的额外上下文数据（如主 URL、自定义标记），使回调能访问请求上下文中的附加参数。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "callback"
  - "cb_kwargs"
  - "数据传递"
triggers:
  - "回调函数需要访问请求上下文中的额外参数"
  - "需要在多级请求间传递主 URL 或自定义标记"
examples:
  - input: "构造 Request 时传入 cb_kwargs={'main_url': main_url, 'foo': foo}"
    output: "def parse_page2(self, response, main_url, foo): yield dict(main_url=main_url, other_url=response.url, foo=foo)"
    notes: "回调签名显式声明 main_url 与 foo 以接收 cb_kwargs 数据"
---

# Scrapy 回调附加数据传递

通过 Request 的 cb_kwargs 向回调函数传递 response 之外的额外上下文数据（如主 URL、自定义标记），使回调能访问请求上下文中的附加参数。

## Prompt

在构造 Request 时，将回调所需的额外上下文放入 cb_kwargs 字典；回调函数签名需显式声明对应的关键字参数，Scrapy 会在调用回调时把这些数据作为关键字参数传入。确保回调签名与 cb_kwargs 的键一致，避免参数缺失或多余。

## Objective

向回调函数传递额外上下文数据
## Applicable Signals

- 回调需要 response 之外的上下文参数
- 多级请求间需要携带主 URL 或自定义标记

## Contraindications

- 回调仅依赖 response 本身即可完成解析

## Intervention Moves

- 在 Request 中设置 cb_kwargs 字典携带附加数据
- 在回调函数签名中声明对应的关键字参数以接收数据

## Workflow Steps

- 确定回调所需的额外上下文数据
- 构造 Request 时将数据放入 cb_kwargs
- 在回调函数签名中声明匹配的关键字参数
- 在回调内使用接收到的参数构造输出

## Constraints

- cb_kwargs 的键必须与回调函数签名中的参数名一致

## Cautions

- 参数名不匹配会导致回调调用失败或数据缺失

## Output Contract

- 回调函数签名包含附加参数并正确接收传入数据

## Example Therapist Responses

### Example 1

- Client/Input: 构造 Request 时传入 cb_kwargs={'main_url': main_url, 'foo': foo}
- Therapist/Output: def parse_page2(self, response, main_url, foo): yield dict(main_url=main_url, other_url=response.url, foo=foo)
- Notes: 回调签名显式声明 main_url 与 foo 以接收 cb_kwargs 数据

## Triggers

- 回调函数需要访问请求上下文中的额外参数
- 需要在多级请求间传递主 URL 或自定义标记

## Examples

### Example 1

Input:

  构造 Request 时传入 cb_kwargs={'main_url': main_url, 'foo': foo}

Output:

  def parse_page2(self, response, main_url, foo): yield dict(main_url=main_url, other_url=response.url, foo=foo)

Notes:

  回调签名显式声明 main_url 与 foo 以接收 cb_kwargs 数据
