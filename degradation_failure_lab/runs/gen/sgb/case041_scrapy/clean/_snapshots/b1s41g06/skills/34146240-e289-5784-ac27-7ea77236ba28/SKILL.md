---
id: "34146240-e289-5784-ac27-7ea77236ba28"
name: "Scrapy 请求头与 Cookie 配置规则"
description: "在构造 Scrapy Request 时正确设置 headers 与 cookies：headers 值可为字符串或列表，None 表示不发送该头；设置 Cookie 必须使用 cookies 参数而非 Cookie 头。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "headers"
  - "cookies"
  - "request_configuration"
triggers:
  - "需要为请求设置自定义 HTTP 头"
  - "需要为请求携带 Cookie"
  - "请求头需要多值或需要禁用某个头"
examples:
  - input: "需要为请求携带会话 Cookie"
    output: "Request(url, cookies={'session': 'abc'})，不使用 Cookie 头"
    notes: "Cookie 头不被 CookiesMiddleware 处理"
---

# Scrapy 请求头与 Cookie 配置规则

在构造 Scrapy Request 时正确设置 headers 与 cookies：headers 值可为字符串或列表，None 表示不发送该头；设置 Cookie 必须使用 cookies 参数而非 Cookie 头。

## Prompt

构造 Scrapy Request 时，按以下规则配置请求头与 Cookie：
1) headers 使用 dict，值可为字符串（单值头）或列表（多值头）；若某头不应发送，将其值设为 None。
2) 需要为请求携带 Cookie 时，使用 cookies 参数（dict 或 list 两种形式），不要通过 Cookie 头设置。
3) 若已通过 Cookie 头设置 Cookie，提示该 Cookie 不会被 CookiesMiddleware 处理，应改用 cookies 参数。
4) 输出构造好的 Request 对象或配置片段，并说明 headers 与 cookies 的设置方式。

## Objective

确保请求头与 Cookie 按 Scrapy 约定正确配置，避免 Cookie 头被 CookiesMiddleware 忽略
## Applicable Signals

- 需要为请求设置自定义 HTTP 头
- 需要为请求携带 Cookie
- 需要设置多值头或禁用某个头

## Contraindications

- 仅需默认请求头且无 Cookie 需求

## Intervention Moves

- 使用 headers dict 设置请求头，值可为字符串或列表
- 将不需要发送的头值设为 None
- 使用 cookies 参数（dict 或 list）设置 Cookie，而非 Cookie 头

## Workflow Steps

- 确认请求是否需要自定义头或 Cookie
- 在 headers 中以字符串或列表设置头值，必要时用 None 禁用某头
- 需要 Cookie 时使用 cookies 参数而非 Cookie 头
- 检查配置并输出 Request 对象或配置片段

## Constraints

- headers 值只能是字符串、列表或 None
- Cookie 必须通过 cookies 参数设置，Cookie 头不被 CookiesMiddleware 处理

## Cautions

- 通过 Cookie 头设置的 Cookie 会被 CookiesMiddleware 忽略，这是已知限制

## Output Contract

- 构造出 headers 与 cookies 参数正确设置的 Request 对象

## Example Therapist Responses

### Example 1

- Client/Input: 需要为请求携带会话 Cookie
- Therapist/Output: Request(url, cookies={'session': 'abc'})，不使用 Cookie 头
- Notes: Cookie 头不被 CookiesMiddleware 处理

## Triggers

- 需要为请求设置自定义 HTTP 头
- 需要为请求携带 Cookie
- 请求头需要多值或需要禁用某个头

## Examples

### Example 1

Input:

  需要为请求携带会话 Cookie

Output:

  Request(url, cookies={'session': 'abc'})，不使用 Cookie 头

Notes:

  Cookie 头不被 CookiesMiddleware 处理
