---
id: "1807d10a-2439-5ddd-987e-1778302c69c5"
name: "Response.request 归属与可用范围判定"
description: "说明 Scrapy 中 Response.request 的赋值时机、重定向后新请求的归属规则，以及该属性仅在 spider 代码与 Spider Middlewares 中可用、在 Downloader Middlewares 与 response_downloaded 信号处理器中不可用的边界。用于排查 Response.request.url 与 Response.url 不一致或属性缺失问题。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request-response"
  - "response.request"
  - "重定向"
  - "属性语义"
triggers:
  - "需要确认 Response.request 在何处被赋值"
  - "遇到 Response.request.url 与 Response.url 不一致"
  - "在 Downloader Middleware 或 response_downloaded 信号中读取 Response.request 失败"
examples:
  - input: "在 Downloader Middleware 中读取 response.request 得到缺失或异常"
    output: "该属性在 Downloader Middlewares 中不可用，应改用其他方式获取 Request；仅在 spider 代码与 Spider Middlewares 中可直接访问。"
    notes: "对应可用范围边界"
  - input: "重定向后 Response.request.url 与 Response.url 不一致"
    output: "重定向会基于重定向前请求创建新请求并赋给重定向后的响应，因此两者 URL 可不相等，属预期行为。"
    notes: "对应重定向归属规则"
---

# Response.request 归属与可用范围判定

说明 Scrapy 中 Response.request 的赋值时机、重定向后新请求的归属规则，以及该属性仅在 spider 代码与 Spider Middlewares 中可用、在 Downloader Middlewares 与 response_downloaded 信号处理器中不可用的边界。用于排查 Response.request.url 与 Response.url 不一致或属性缺失问题。

## Prompt

当需要判断 Response.request 的来源或可访问范围时，按以下要点给出结论：
1. 赋值时机：Response.request 由 Scrapy 引擎在响应与请求通过全部 Downloader Middlewares 之后赋值。
2. 重定向归属：HTTP 重定向会基于重定向前请求创建新请求，新请求继承大部分相同元数据与原始请求属性，并被赋给重定向后的响应，而非沿用原请求。
3. URL 差异：因此 Response.request.url 不总等于 Response.url。
4. 可用范围：该属性仅在 spider 代码与 Spider Middlewares 中可用；在 Downloader Middlewares 与 response_downloaded 信号处理器中不可用（Downloader Middleware 中可通过其他方式获得 Request）。
输出应明确属性可用阶段与重定向归属规则的判断结论。

## Objective

正确判断 Response.request 的赋值来源与可访问范围，避免在错误阶段读取该属性
## Applicable Signals

- 需要确认 Response.request 的赋值时机
- Response.request.url 与 Response.url 不一致
- 在 Downloader Middleware 或 response_downloaded 信号处理器中读取 Response.request 失败

## Contraindications

- 需要自定义请求指纹逻辑
- 需要构造表单或 JSON 请求

## Intervention Moves

- 确认属性由引擎在响应与请求通过全部 Downloader Middlewares 后赋值
- 识别重定向场景：新请求基于重定向前请求创建并赋给重定向后的响应
- 核对读取位置是否属于 spider 代码或 Spider Middlewares
- 若在 Downloader Middleware 中需要 Request，改用其他可用方式获取

## Workflow Steps

- 判断问题属于赋值时机、重定向归属还是可访问范围
- 依据赋值时机与重定向规则解释 Response.request 的来源
- 核对读取代码所处阶段，确认是否在允许范围内
- 给出可用阶段与归属规则的判断结论

## Constraints

- 该属性仅在 spider 代码与 Spider Middlewares 中可用
- 在 Downloader Middlewares 与 response_downloaded 信号处理器中不可用
- 重定向响应携带的是新创建的请求而非原请求

## Cautions

- Response.request.url 不总等于 Response.url，比较 URL 时需注意重定向

## Output Contract

- 明确该属性可用阶段与重定向归属规则的判断结论

## Example Therapist Responses

### Example 1

- Client/Input: 在 Downloader Middleware 中读取 response.request 得到缺失或异常
- Therapist/Output: 该属性在 Downloader Middlewares 中不可用，应改用其他方式获取 Request；仅在 spider 代码与 Spider Middlewares 中可直接访问。
- Notes: 对应可用范围边界

### Example 2

- Client/Input: 重定向后 Response.request.url 与 Response.url 不一致
- Therapist/Output: 重定向会基于重定向前请求创建新请求并赋给重定向后的响应，因此两者 URL 可不相等，属预期行为。
- Notes: 对应重定向归属规则

## Triggers

- 需要确认 Response.request 在何处被赋值
- 遇到 Response.request.url 与 Response.url 不一致
- 在 Downloader Middleware 或 response_downloaded 信号中读取 Response.request 失败

## Examples

### Example 1

Input:

  在 Downloader Middleware 中读取 response.request 得到缺失或异常

Output:

  该属性在 Downloader Middlewares 中不可用，应改用其他方式获取 Request；仅在 spider 代码与 Spider Middlewares 中可直接访问。

Notes:

  对应可用范围边界

### Example 2

Input:

  重定向后 Response.request.url 与 Response.url 不一致

Output:

  重定向会基于重定向前请求创建新请求并赋给重定向后的响应，因此两者 URL 可不相等，属预期行为。

Notes:

  对应重定向归属规则
