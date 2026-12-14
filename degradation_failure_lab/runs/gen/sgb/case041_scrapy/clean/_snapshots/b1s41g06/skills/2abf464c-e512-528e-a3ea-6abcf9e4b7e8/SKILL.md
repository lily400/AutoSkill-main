---
id: "2abf464c-e512-528e-a3ea-6abcf9e4b7e8"
name: "Scrapy 请求序列化与反序列化"
description: "使用 Request.to_dict() 与 request_from_dict() 在 Request 对象与字典之间转换，并在给定 spider 时解析 callback/errback 方法名。适用于持久化或跨进程传递请求。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "serialization"
  - "dict_conversion"
  - "persistence"
triggers:
  - "需要将请求保存为字典或从字典恢复请求"
  - "需要在进程间传递请求"
examples:
  - input: "request.to_dict(spider=self)"
    output: "包含请求数据及 callback/errback 方法名的字典"
    notes: "传入 spider 以便解析回调方法名"
  - input: "request_from_dict(data, spider=self)"
    output: "恢复后的等价 Request 对象"
    notes: "按名称在 spider 上解析 callback/errback"
---

# Scrapy 请求序列化与反序列化

使用 Request.to_dict() 与 request_from_dict() 在 Request 对象与字典之间转换，并在给定 spider 时解析 callback/errback 方法名。适用于持久化或跨进程传递请求。

## Prompt

当需要将 Scrapy Request 持久化为字典或从字典恢复请求时，执行以下步骤：
1. 对目标 Request 调用 to_dict()，得到包含请求数据的字典。
2. 若需在恢复时解析 callback/errback，传入 spider 参数，使方法名被写入字典；若方法无法在 spider 上找到则处理抛出的异常。
3. 恢复时调用 request_from_dict()，若提供 spider，则按名称在 spider 上解析 callback/errback 方法。
4. 校验恢复后的 Request 与原 Request 等价（URL、method、headers、body、callback/errback 等）。
仅做对象与字典之间的转换，不涉及回调数据传递或指纹计算。

## Objective

在 Request 对象与字典表示之间可靠转换
## Applicable Signals

- 需要将请求保存为字典或从字典恢复请求
- 需要在进程间传递请求

## Contraindications

- 请求仅在内存中直接使用
- 无需持久化或传输

## Intervention Moves

- 调用 Request.to_dict() 生成字典
- 传入 spider 以在字典中包含 callback/errback 方法名
- 调用 request_from_dict() 恢复 Request，并在给定 spider 时解析 callback/errback

## Workflow Steps

- 对目标 Request 调用 to_dict() 得到字典
- 如需恢复时解析回调，传入 spider 参数；若方法名无法在 spider 上找到则处理异常
- 调用 request_from_dict() 恢复 Request，若提供 spider 则按名称解析 callback/errback
- 校验恢复后的 Request 与原 Request 等价

## Constraints

- 仅在需要持久化或跨进程传递请求时使用
- 传入 spider 时须确保 callback/errback 方法名可在 spider 上解析

## Cautions

- 若 spider 上找不到对应 callback/errback 方法，to_dict() 会抛出异常

## Output Contract

- 可还原为等价 Request 的字典或已恢复的 Request 对象

## Example Therapist Responses

### Example 1

- Client/Input: request.to_dict(spider=self)
- Therapist/Output: 包含请求数据及 callback/errback 方法名的字典
- Notes: 传入 spider 以便解析回调方法名

### Example 2

- Client/Input: request_from_dict(data, spider=self)
- Therapist/Output: 恢复后的等价 Request 对象
- Notes: 按名称在 spider 上解析 callback/errback

## Triggers

- 需要将请求保存为字典或从字典恢复请求
- 需要在进程间传递请求

## Examples

### Example 1

Input:

  request.to_dict(spider=self)

Output:

  包含请求数据及 callback/errback 方法名的字典

Notes:

  传入 spider 以便解析回调方法名

### Example 2

Input:

  request_from_dict(data, spider=self)

Output:

  恢复后的等价 Request 对象

Notes:

  按名称在 spider 上解析 callback/errback
