---
id: "d5ba5bea-dbfa-548e-b8e6-8fc8e9e6fd2a"
name: "Scrapy Request 复制与替换"
description: "使用 Request.copy() 或 Request.replace() 基于现有请求派生新请求，仅覆盖指定字段，其余成员与原请求保持一致；meta 与 cb_kwargs 默认浅拷贝。适用于需要在保留原请求上下文的前提下修改 URL、回调、优先级等字段时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "copy"
  - "replace"
  - "request_mutation"
triggers:
  - "需要基于已有请求改动少量字段"
  - "需要复用原请求的 meta 或 cb_kwargs 上下文"
  - "需要复制一个 Request 对象"
examples:
  - input: "基于已有 request 修改 url 与 priority"
    output: "request.replace(url=new_url, priority=10)"
    notes: "meta 与 cb_kwargs 默认浅拷贝"
  - input: "原样复制一个 request"
    output: "request.copy()"
    notes: "返回副本"
---

# Scrapy Request 复制与替换

使用 Request.copy() 或 Request.replace() 基于现有请求派生新请求，仅覆盖指定字段，其余成员与原请求保持一致；meta 与 cb_kwargs 默认浅拷贝。适用于需要在保留原请求上下文的前提下修改 URL、回调、优先级等字段时。

## Prompt

当需要基于已有 Request 派生新请求时：
1. 若只需原样复制，调用 Request.copy() 得到副本。
2. 若需改动部分字段，调用 Request.replace(...)，仅传入要覆盖的关键字参数（如 url、method、headers、body、cookies、meta、flags、encoding、priority、dont_filter、callback、errback、cb_kwargs）。
3. 注意 replace() 默认对 cb_kwargs 与 meta 做浅拷贝；若需修改嵌套结构，显式传入新的 meta/cb_kwargs 值，避免意外共享。
4. 确认返回的新 Request 中未指定的成员与原请求一致。

## Objective

在保留原请求成员的前提下安全派生修改后的 Request 对象
## Applicable Signals

- 已有可复用的 Request 对象
- 仅需覆盖部分请求字段
- 需要继承原请求的 meta 或 cb_kwargs

## Contraindications

- 需要完全独立的新请求且无继承字段
- 需要深拷贝嵌套 meta 结构时未显式处理

## Intervention Moves

- 调用 Request.copy() 生成副本
- 调用 Request.replace(...) 并仅传入需覆盖的字段
- 对嵌套 meta/cb_kwargs 显式传入新值以避免浅拷贝共享

## Workflow Steps

- 判断是纯复制还是需覆盖字段
- 纯复制用 copy()，需覆盖用 replace(...)
- 仅传入要修改的关键字参数
- 检查未指定成员与原请求一致，必要时显式处理 meta/cb_kwargs 浅拷贝

## Constraints

- replace() 的 cb_kwargs 与 meta 默认浅拷贝
- 仅覆盖显式传入的字段，其余成员保持不变

## Cautions

- 浅拷贝可能导致嵌套结构被共享修改，需显式传入新值

## Output Contract

- 返回一个字段正确覆盖、其余成员与原请求一致的新 Request 对象

## Example Therapist Responses

### Example 1

- Client/Input: 基于已有 request 修改 url 与 priority
- Therapist/Output: request.replace(url=new_url, priority=10)
- Notes: meta 与 cb_kwargs 默认浅拷贝

### Example 2

- Client/Input: 原样复制一个 request
- Therapist/Output: request.copy()
- Notes: 返回副本

## Triggers

- 需要基于已有请求改动少量字段
- 需要复用原请求的 meta 或 cb_kwargs 上下文
- 需要复制一个 Request 对象

## Examples

### Example 1

Input:

  基于已有 request 修改 url 与 priority

Output:

  request.replace(url=new_url, priority=10)

Notes:

  meta 与 cb_kwargs 默认浅拷贝

### Example 2

Input:

  原样复制一个 request

Output:

  request.copy()

Notes:

  返回副本
