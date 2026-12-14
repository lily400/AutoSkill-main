---
id: "aee9653a-017d-5155-a042-c6bcc6809242"
name: "Scrapy Response 对象构造与属性访问"
description: "按参数构造 Scrapy Response 对象并读取其核心属性（url、status、headers、body、flags、request、certificate、ip_address、protocol）；用于需要手动创建响应或读取响应元数据的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "response"
  - "api-reference"
  - "request-response"
triggers:
  - "需要手动构造 Response 对象"
  - "需要读取响应的状态码、头、正文或来源 IP"
  - "需要访问响应的 protocol 或 SSL certificate 元数据"
examples:
  - input: "需要构造一个状态码为 200、正文为 bytes 的响应"
    output: "Response(url=..., status=200, headers={...}, body=b'...')"
    notes: "status 默认即为 200"
  - input: "需要读取响应的来源 IP 与协议"
    output: "response.ip_address、response.protocol"
    notes: "protocol 例如 HTTP/1.0、HTTP/1.1、h2"
---

# Scrapy Response 对象构造与属性访问

按参数构造 Scrapy Response 对象并读取其核心属性（url、status、headers、body、flags、request、certificate、ip_address、protocol）；用于需要手动创建响应或读取响应元数据的场景。

## Prompt

当需要手动构造 Response 对象或读取响应元数据时使用本参考。构造时按参数传入 url、status（默认 200）、headers（单值用字符串、多值用列表）、body（bytes）、flags（列表，会被浅拷贝）、request（生成该响应的 Request）、certificate、ip_address、protocol。读取时直接访问对应属性。若需要解码后的文本正文，改用 TextResponse 等编码感知子类并通过 response.text 获取。

## Objective

正确构造 Response 并读取其核心属性
## Applicable Signals

- 需要手动构造 Response 对象
- 需要读取响应的状态码、头、正文或来源 IP

## Contraindications

- 需要解码文本正文时应改用 TextResponse 子类并通过 response.text 获取

## Intervention Moves

- 按参数构造 Response：url、status（默认 200）、headers、body、flags、request、certificate、ip_address、protocol
- headers 单值用字符串、多值用列表
- flags 传入列表时会被浅拷贝
- 读取属性：response.url、response.status、response.headers、response.body、response.flags、response.request、response.certificate、response.ip_address、response.protocol

## Workflow Steps

- 确认是构造新 Response 还是读取已有 Response 的属性
- 构造时按参数传入 url、status、headers、body、flags、request、certificate、ip_address、protocol
- 读取时直接访问对应属性
- 若需解码文本正文，改用 TextResponse 子类并访问 response.text

## Constraints

- body 为 bytes 类型
- headers 的 dict 值可为字符串（单值）或列表（多值）
- status 默认值为 200
- flags 传入列表会被浅拷贝

## Cautions

- 不要用 Response.body 直接当作文本使用，需解码时应使用 TextResponse 子类

## Output Contract

- 可用的 Response 实例或读取到的属性值

## Example Therapist Responses

### Example 1

- Client/Input: 需要构造一个状态码为 200、正文为 bytes 的响应
- Therapist/Output: Response(url=..., status=200, headers={...}, body=b'...')
- Notes: status 默认即为 200

### Example 2

- Client/Input: 需要读取响应的来源 IP 与协议
- Therapist/Output: response.ip_address、response.protocol
- Notes: protocol 例如 HTTP/1.0、HTTP/1.1、h2

## Triggers

- 需要手动构造 Response 对象
- 需要读取响应的状态码、头、正文或来源 IP
- 需要访问响应的 protocol 或 SSL certificate 元数据

## Examples

### Example 1

Input:

  需要构造一个状态码为 200、正文为 bytes 的响应

Output:

  Response(url=..., status=200, headers={...}, body=b'...')

Notes:

  status 默认即为 200

### Example 2

Input:

  需要读取响应的来源 IP 与协议

Output:

  response.ip_address、response.protocol

Notes:

  protocol 例如 HTTP/1.0、HTTP/1.1、h2
