---
id: "63282628-b5c6-5a0a-be3b-e6ef3d5e4dbe"
name: "Scrapy 请求去重过滤控制"
description: "通过设置 Request 的 dont_filter 属性，控制单个请求是否可被支持过滤的组件去重过滤；start_urls 生成的请求默认启用该属性。适用于需要强制保留重复请求或确认默认去重行为时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "dont_filter"
  - "去重"
  - "request_scheduling"
triggers:
  - "需要防止重复请求被过滤掉"
  - "需要确认 start_urls 请求的默认过滤行为"
  - "构造 Request 时需明确去重开关"
examples:
  - input: "需要重复抓取同一 URL 但请求被去重过滤丢弃"
    output: "构造 Request 时设置 dont_filter=True，使该请求不被过滤组件过滤"
    notes: "仅影响该单个请求"
---

# Scrapy 请求去重过滤控制

通过设置 Request 的 dont_filter 属性，控制单个请求是否可被支持过滤的组件去重过滤；start_urls 生成的请求默认启用该属性。适用于需要强制保留重复请求或确认默认去重行为时。

## Prompt

在构造或修改 Scrapy Request 时，明确设置 dont_filter 取值：需要防止重复请求被过滤时设为 True，需要依赖默认去重行为时保持 False（默认）。注意 start_urls 生成的请求默认 dont_filter=True。仅处理单请求级别的去重开关，不涉及全局去重策略或请求指纹生成。

## Objective

正确控制单个请求是否参与去重过滤
## Applicable Signals

- 重复请求被过滤组件丢弃
- 需要强制保留重复请求
- 需确认 start_urls 请求的默认过滤行为

## Contraindications

- 需要全局修改去重策略而非单请求级别
- 请求本身无需去重考量

## Intervention Moves

- 将 dont_filter 设为 True 以阻止支持过滤的组件过滤该请求
- 保持 dont_filter 为默认 False 以允许去重过滤
- 确认 start_urls 生成的请求默认 dont_filter=True

## Workflow Steps

- 判断该请求是否需要绕过去重过滤
- 若需保留重复请求，设置 dont_filter=True；否则保持默认 False
- 确认 start_urls 请求默认已启用 dont_filter=True
- 验证请求按预期进入或绕过过滤组件

## Constraints

- dont_filter 仅作用于单请求级别
- 默认值为 False
- start_urls 生成的请求默认 dont_filter=True

## Cautions

- 不要用 dont_filter 替代全局去重策略配置
- 对无需去重考量的请求不必显式设置

## Output Contract

- 请求携带正确的 dont_filter 取值并按预期进入或绕过过滤组件

## Example Therapist Responses

### Example 1

- Client/Input: 需要重复抓取同一 URL 但请求被去重过滤丢弃
- Therapist/Output: 构造 Request 时设置 dont_filter=True，使该请求不被过滤组件过滤
- Notes: 仅影响该单个请求

## Triggers

- 需要防止重复请求被过滤掉
- 需要确认 start_urls 请求的默认过滤行为
- 构造 Request 时需明确去重开关

## Examples

### Example 1

Input:

  需要重复抓取同一 URL 但请求被去重过滤丢弃

Output:

  构造 Request 时设置 dont_filter=True，使该请求不被过滤组件过滤

Notes:

  仅影响该单个请求
