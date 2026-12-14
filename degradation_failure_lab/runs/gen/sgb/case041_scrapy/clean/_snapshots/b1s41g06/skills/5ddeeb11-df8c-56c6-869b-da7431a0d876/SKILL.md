---
id: "5ddeeb11-df8c-56c6-869b-da7431a0d876"
name: "Scrapy 链接跟进请求生成"
description: "在解析阶段使用 response.follow 或 response.follow_all 从当前响应中生成后续 Request，支持相对 URL、Link 对象、Selector 或属性 Selector，并可用 css/xpath 参数批量提取链接。适用于需要翻页或深入详情页的抓取场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "follow"
  - "follow_all"
  - "parse"
  - "crawl_navigation"
triggers:
  - "需要跟进详情页链接"
  - "需要跟进下一页或分页链接"
  - "已定位到 a/link 元素的 Selector 或属性 Selector"
  - "需要基于 css/xpath 批量提取链接并生成请求"
examples:
  - input: "response.follow(response.css('a.my_link')[0])"
    output: "返回一个跟进该链接的 Request 实例"
  - input: "response.follow_all(css='a::attr(href)')"
    output: "返回跟进所有匹配链接的 Request 生成器"
---

# Scrapy 链接跟进请求生成

在解析阶段使用 response.follow 或 response.follow_all 从当前响应中生成后续 Request，支持相对 URL、Link 对象、Selector 或属性 Selector，并可用 css/xpath 参数批量提取链接。适用于需要翻页或深入详情页的抓取场景。

## Prompt

当解析响应并需要跟进链接时，使用 response.follow(url, ...) 生成单个 Request，或使用 response.follow_all(urls/css/xpath, ...) 生成 Request 生成器。url 可为相对 URL、Link 对象、指向 <link>/<a> 元素的 Selector，或属性 Selector（非 SelectorList）。follow_all 中 urls、css、xpath 三者只能选其一；无法取得链接的 Selector（如缺少 href 的 a 标签）不会产生请求。将生成的 Request 或生成器返回给调度器继续抓取。

## Objective

从响应中生成跟进链接的 Request 实例
## Applicable Signals

- 解析阶段已获得 Response 对象
- 页面包含指向详情页或下一页的链接
- 已通过 css/xpath 定位到 a 或 link 元素

## Contraindications

- 目标 URL 需完全自定义构造而非从响应提取
- 链接元素缺少有效链接属性（如缺少 href）
- 需要同时传入 urls、css、xpath 中的多个参数

## Intervention Moves

- 使用 response.follow(url) 生成单个跟进 Request
- 使用 response.follow_all(urls) 生成 Request 生成器
- 使用 follow_all 的 css 或 xpath 参数批量提取链接
- 将属性 Selector（如 response.css('a::attr(href)')[0]）作为 url 传入

## Workflow Steps

- 确认当前处于解析阶段并持有 Response 对象
- 定位目标链接：相对 URL、Link 对象、Selector 或属性 Selector
- 单个链接使用 response.follow(url, ...)，多个链接使用 response.follow_all(...)
- follow_all 中仅在 urls、css、xpath 中选择一个参数
- 将生成的 Request 或 Request 生成器返回给调度器

## Constraints

- follow 接受与 Request.__init__() 相同的参数
- follow_all 的 urls、css、xpath 三者只能选其一
- url 参数不接受 SelectorList，需使用单个 Selector 或属性 Selector

## Cautions

- 无法取得链接的 Selector（如无 href 的 a 标签）不会产生请求
- 相对 URL 会被自动解析，无需手动拼接绝对地址

## Output Contract

- 产出 Request 实例或 Request 生成器，交由调度器继续抓取

## Example Therapist Responses

### Example 1

- Client/Input: response.follow(response.css('a.my_link')[0])
- Therapist/Output: 返回一个跟进该链接的 Request 实例

### Example 2

- Client/Input: response.follow_all(css='a::attr(href)')
- Therapist/Output: 返回跟进所有匹配链接的 Request 生成器

## Triggers

- 需要跟进详情页链接
- 需要跟进下一页或分页链接
- 已定位到 a/link 元素的 Selector 或属性 Selector
- 需要基于 css/xpath 批量提取链接并生成请求

## Examples

### Example 1

Input:

  response.follow(response.css('a.my_link')[0])

Output:

  返回一个跟进该链接的 Request 实例

### Example 2

Input:

  response.follow_all(css='a::attr(href)')

Output:

  返回跟进所有匹配链接的 Request 生成器
