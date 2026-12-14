---
id: "61c47099-2955-5d85-ae41-da487b814e96"
name: "Scrapy 响应类型选择与解析"
description: "根据响应内容特征选择合适的 Scrapy Response 子类（TextResponse/HtmlResponse/XmlResponse/JsonResponse），并调用对应解析方法（json()、urljoin()、编码自动发现）提取数据。适用于需要从已有响应中解析 JSON、构造绝对 URL，或对 HTML/XML 响应进行编码自动发现的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "response"
  - "parsing"
  - "json"
  - "urljoin"
  - "encoding"
triggers:
  - "需要从响应中提取 JSON 数据"
  - "需要基于响应构造绝对 URL"
  - "响应为 HTML/XML 且需自动发现编码"
---

# Scrapy 响应类型选择与解析

根据响应内容特征选择合适的 Scrapy Response 子类（TextResponse/HtmlResponse/XmlResponse/JsonResponse），并调用对应解析方法（json()、urljoin()、编码自动发现）提取数据。适用于需要从已有响应中解析 JSON、构造绝对 URL，或对 HTML/XML 响应进行编码自动发现的场景。

## Prompt

面对一个已有的 Scrapy Response 对象时：
1. 判断响应内容类型：若 Content-Type 为 JSON MIME 类型，使用 JsonResponse；若为 HTML，使用 HtmlResponse；若为 XML，使用 XmlResponse；其他文本使用 TextResponse。
2. 需要结构化数据时，调用 json() 反序列化为 Python 对象（结果在首次调用后缓存）。
3. 需要绝对 URL 时，调用 urljoin(url)，基址优先取 <base> 标签，否则取 Response.url。
4. 依赖编码自动发现时，HtmlResponse 依据 meta http-equiv、XmlResponse 依据 XML 声明行推断编码。
5. 输出解析后的 Python 对象或绝对 URL。

## Objective

为给定响应选择正确的 Response 子类并正确解析其内容
## Applicable Signals

- 响应 Content-Type 为 JSON MIME 类型
- 响应为 HTML 且含 meta http-equiv 编码声明
- 响应为 XML 且含 XML 声明行
- 需要将相对 URL 转为绝对 URL

## Contraindications

- 响应为二进制或非文本内容
- 需要发起新请求而非解析现有响应

## Intervention Moves

- 按 Content-Type 选择 JsonResponse/HtmlResponse/XmlResponse/TextResponse
- 调用 json() 反序列化 JSON 文档
- 调用 urljoin() 结合 <base> 标签或 Response.url 构造绝对 URL
- 利用子类的编码自动发现机制确定编码

## Workflow Steps

- 识别响应内容类型与 MIME
- 选择对应 Response 子类
- 调用 json() 或 urljoin() 等解析方法
- 返回解析结果

## Constraints

- json() 结果在首次调用后缓存
- urljoin 基址优先取 <base> 标签，否则取 Response.url

## Cautions

- JsonResponse 仅适用于 Content-Type 为 JSON MIME 类型的响应
- 编码自动发现依赖 HTML meta 或 XML 声明，缺失时可能回退默认编码

## Output Contract

- 返回解析后的 Python 对象（如 json() 结果）或绝对 URL 字符串

## Triggers

- 需要从响应中提取 JSON 数据
- 需要基于响应构造绝对 URL
- 响应为 HTML/XML 且需自动发现编码
