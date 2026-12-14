---
id: "1901a7f9-0913-5281-ad65-ecd982c5c33a"
name: "请求指纹规范化与稳定哈希"
description: "在自定义请求指纹器中复用 scrapy.utils.request.fingerprint() 的标准规范化逻辑：对 URL 做规范化（参数顺序归一、忽略会话 cookie 等随机成分）并结合 method 与 body 生成稳定 SHA1 哈希，使指向同一资源的等价请求得到相同指纹。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request-fingerprint"
  - "url-canonicalization"
  - "deduplication"
triggers:
  - "两个 URL 参数顺序不同但指向同一资源"
  - "URL 含随机会话 cookie 需在指纹中忽略"
  - "在自定义 fingerprinter 中需要复用标准规范化逻辑"
examples:
  - input: "http://www.example.com/query?id=111&cat=222 与 http://www.example.com/query?cat=222&id=111"
    output: "两者返回相同 bytes 指纹"
    notes: "参数顺序不同但指向同一资源"
  - input: "含随机会话 cookie 的已认证页面请求"
    output: "指纹忽略会话 id 随机成分，保持稳定"
    notes: "会话 cookie 不应影响指纹"
---

# 请求指纹规范化与稳定哈希

在自定义请求指纹器中复用 scrapy.utils.request.fingerprint() 的标准规范化逻辑：对 URL 做规范化（参数顺序归一、忽略会话 cookie 等随机成分）并结合 method 与 body 生成稳定 SHA1 哈希，使指向同一资源的等价请求得到相同指纹。

## Prompt

当需要为请求生成稳定指纹时，在自定义 fingerprinter 的 fingerprint(request) 方法中调用 scrapy.utils.request.fingerprint()（默认参数即可覆盖常见场景）。它会先对 request.url 做规范化（canonicalize_url），再结合 request.method 与 request.body 生成 SHA1 哈希，返回 bytes 结果。注意遵守请求指纹限制约束，不要引入会破坏等价性的随机成分。

## Objective

对请求 URL 做规范化并生成稳定指纹哈希
## Applicable Signals

- 等价 URL 仅参数顺序不同
- URL 含随机会话 cookie 等应忽略成分
- 需要返回唯一标识请求的 bytes

## Contraindications

- 需要完全自定义非 URL 维度的指纹逻辑
- 需要改变默认指纹器整体配置流程（应使用指纹器配置技能）

## Intervention Moves

- 调用 scrapy.utils.request.fingerprint() 并采用默认参数
- 依赖 canonicalize_url 对 request.url 做规范化
- 结合 request.method 与 request.body 生成 SHA1 哈希
- 在 fingerprint(request) 中返回该 bytes 结果

## Workflow Steps

- 确认请求等价性来源（参数顺序、会话 cookie 等）
- 在 fingerprint(request) 方法中调用 scrapy.utils.request.fingerprint()
- 返回生成的 bytes 指纹
- 校验等价请求得到相同指纹

## Constraints

- fingerprint() 必须返回 bytes 对象
- 默认实现基于 canonicalize_url 后的 request.url 及 request.method、request.body
- 须遵守请求指纹限制约束

## Cautions

- 会话 id 等随机成分应被忽略，否则等价请求指纹不一致
- 不要引入破坏等价性的额外维度

## Output Contract

- 对等价请求返回相同 bytes 指纹

## Example Therapist Responses

### Example 1

- Client/Input: http://www.example.com/query?id=111&cat=222 与 http://www.example.com/query?cat=222&id=111
- Therapist/Output: 两者返回相同 bytes 指纹
- Notes: 参数顺序不同但指向同一资源

### Example 2

- Client/Input: 含随机会话 cookie 的已认证页面请求
- Therapist/Output: 指纹忽略会话 id 随机成分，保持稳定
- Notes: 会话 cookie 不应影响指纹

## Triggers

- 两个 URL 参数顺序不同但指向同一资源
- URL 含随机会话 cookie 需在指纹中忽略
- 在自定义 fingerprinter 中需要复用标准规范化逻辑

## Examples

### Example 1

Input:

  http://www.example.com/query?id=111&cat=222 与 http://www.example.com/query?cat=222&id=111

Output:

  两者返回相同 bytes 指纹

Notes:

  参数顺序不同但指向同一资源

### Example 2

Input:

  含随机会话 cookie 的已认证页面请求

Output:

  指纹忽略会话 id 随机成分，保持稳定

Notes:

  会话 cookie 不应影响指纹
