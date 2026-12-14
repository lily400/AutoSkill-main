---
id: "8b0e7007-a8af-5b89-8118-a04e5657fd87"
name: "TextResponse 编码解析顺序"
description: "按固定优先级解析 Scrapy TextResponse 的响应编码：构造参数 encoding、Content-Type 头声明、响应体声明（HtmlResponse/XmlResponse）、响应体推断。用于需要确定响应文本编码时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "response_handling"
  - "encoding_resolution"
  - "textresponse"
triggers:
  - "需要解码响应体文本"
  - "响应编码不明确或缺失"
  - "需要确认 TextResponse 使用哪个编码"
---

# TextResponse 编码解析顺序

按固定优先级解析 Scrapy TextResponse 的响应编码：构造参数 encoding、Content-Type 头声明、响应体声明（HtmlResponse/XmlResponse）、响应体推断。用于需要确定响应文本编码时。

## Prompt

当需要确定 Scrapy TextResponse 的文本编码时，按以下固定顺序逐级尝试解析：1) __init__() 传入的 encoding 参数；2) Content-Type HTTP 头声明的编码（若无效/未知则忽略并继续）；3) 响应体声明的编码（仅 HtmlResponse 与 XmlResponse 提供此功能，TextResponse 本身不提供）；4) 通过观察响应体推断编码（最脆弱，最后尝试）。确定编码后再解码响应文本。

## Objective

确定响应文本的正确编码
## Applicable Signals

- 需要解码响应体文本
- 响应编码不明确或缺失

## Contraindications

- 处理非文本二进制响应

## Intervention Moves

- 优先使用构造参数 encoding
- 其次读取 Content-Type 头声明编码，无效则忽略
- 再次使用响应体声明编码（HtmlResponse/XmlResponse）
- 最后通过观察响应体推断编码

## Workflow Steps

- 检查 __init__() 的 encoding 参数是否已指定
- 检查 Content-Type HTTP 头声明的编码，若无效则忽略并继续
- 检查响应体声明的编码（HtmlResponse/XmlResponse 支持）
- 作为最后手段，通过观察响应体推断编码
- 应用确定的编码解码响应文本

## Constraints

- 必须按固定优先级顺序解析
- Content-Type 头中无效编码应被忽略并继续下一机制
- 响应体推断为最脆弱方法，仅作最后手段

## Cautions

- 响应体推断编码最不可靠，应尽量避免依赖

## Output Contract

- 确定并应用正确的响应编码

## Triggers

- 需要解码响应体文本
- 响应编码不明确或缺失
- 需要确认 TextResponse 使用哪个编码
