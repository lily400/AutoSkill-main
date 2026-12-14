---
id: "dcb51d8e-5347-5b96-9316-f4cb32ac7755"
name: "Scrapy 从 cURL 命令构造请求"
description: "使用 Request.from_curl 从 cURL 命令字符串创建等价 Scrapy Request，自动填充 HTTP 方法、URL、头、cookie 与 body；适用于已有 cURL 命令需快速复现为爬虫请求的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "curl"
  - "request_construction"
triggers:
  - "已有 cURL 命令需转为 Scrapy 请求"
  - "需要复现特定 HTTP 请求"
  - "需要从浏览器复制的 cURL 快速生成 Request"
examples:
  - input: "一段包含方法、URL、头与 body 的 cURL 命令"
    output: "Request.from_curl(curl_command) 返回等价 Request 对象"
    notes: "默认忽略未知选项"
  - input: "含未知选项的 cURL 命令且需报错"
    output: "Request.from_curl(curl_command, ignore_unknown_options=False) 在遇到未知选项时抛出错误"
    notes: "严格校验模式"
---

# Scrapy 从 cURL 命令构造请求

使用 Request.from_curl 从 cURL 命令字符串创建等价 Scrapy Request，自动填充 HTTP 方法、URL、头、cookie 与 body；适用于已有 cURL 命令需快速复现为爬虫请求的场景。

## Prompt

当调用方提供 cURL 命令字符串并希望得到等价 Scrapy Request 时使用本技能。
1. 确认输入为完整 cURL 命令字符串。
2. 调用 Request.from_curl(curl_command, **kwargs)，kwargs 与 Request 类参数一致，且优先覆盖 cURL 命令中的同名参数。
3. 默认忽略无法识别的选项；若需在遇到未知选项时报错，传入 ignore_unknown_options=False。
4. 返回构造出的 Request 对象，并说明其方法、URL、头、cookie、body 的填充来源。
仅执行 cURL 到 Request 的单一转换，不扩展到回调传参、序列化或指纹等其它能力。

## Objective

将 cURL 命令转换为等价 Scrapy Request
## Applicable Signals

- 调用方持有 cURL 命令字符串
- 需要复现特定 HTTP 请求的方法、URL、头、cookie 与 body

## Contraindications

- 请求参数需完全手工构造
- cURL 命令包含无法识别的选项且不希望报错

## Intervention Moves

- 解析 cURL 命令字符串并调用 Request.from_curl
- 通过 kwargs 覆盖 cURL 命令中的同名参数
- 按需设置 ignore_unknown_options=False 使未知选项报错

## Workflow Steps

- 获取完整 cURL 命令字符串
- 调用 Request.from_curl，传入需要覆盖的 Request 参数
- 根据是否需要严格校验未知选项设置 ignore_unknown_options
- 返回等价 Request 对象并说明填充内容

## Constraints

- kwargs 与 Request 类参数一致，并优先于 cURL 命令中的同名参数
- 默认忽略无法识别的选项

## Cautions

- 未知选项默认被忽略，可能掩盖命令中的错误；需要严格校验时显式传入 ignore_unknown_options=False

## Output Contract

- 返回与 cURL 命令等价的 Request 对象，其方法、URL、头、cookie 与 body 已按命令填充。

## Example Therapist Responses

### Example 1

- Client/Input: 一段包含方法、URL、头与 body 的 cURL 命令
- Therapist/Output: Request.from_curl(curl_command) 返回等价 Request 对象
- Notes: 默认忽略未知选项

### Example 2

- Client/Input: 含未知选项的 cURL 命令且需报错
- Therapist/Output: Request.from_curl(curl_command, ignore_unknown_options=False) 在遇到未知选项时抛出错误
- Notes: 严格校验模式

## Triggers

- 已有 cURL 命令需转为 Scrapy 请求
- 需要复现特定 HTTP 请求
- 需要从浏览器复制的 cURL 快速生成 Request

## Examples

### Example 1

Input:

  一段包含方法、URL、头与 body 的 cURL 命令

Output:

  Request.from_curl(curl_command) 返回等价 Request 对象

Notes:

  默认忽略未知选项

### Example 2

Input:

  含未知选项的 cURL 命令且需报错

Output:

  Request.from_curl(curl_command, ignore_unknown_options=False) 在遇到未知选项时抛出错误

Notes:

  严格校验模式
