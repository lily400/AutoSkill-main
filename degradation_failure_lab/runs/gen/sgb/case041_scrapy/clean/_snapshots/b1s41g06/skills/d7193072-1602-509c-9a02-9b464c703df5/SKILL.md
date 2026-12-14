---
id: "d7193072-1602-509c-9a02-9b464c703df5"
name: "Scrapy process_start 异步生成器钩子"
description: "在 spider middleware 中实现 process_start 异步生成器，异步迭代上游 start 输出并逐项 yield，可透传或改写初始 item/request；用于需要拦截 spider 启动阶段产生的初始请求或 item 的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "process_start"
  - "async-generator"
  - "start-iteration"
triggers:
  - "需要拦截 spider 启动时产生的初始请求或 item"
  - "需要在 spider 处理前改写 start 迭代输出"
  - "编写自定义 spider middleware 的启动阶段钩子"
examples:
  - input: "需要透传上游 start 输出"
    output: "async def process_start(self, start):\n    async for item_or_request in start:\n        yield item_or_request"
    notes: "透传示例"
  - input: "需要兼容低于 2.13 的 Scrapy 版本"
    output: "def process_start_requests(self, start, spider):\n    yield from start"
    notes: "同步兼容方法"
---

# Scrapy process_start 异步生成器钩子

在 spider middleware 中实现 process_start 异步生成器，异步迭代上游 start 输出并逐项 yield，可透传或改写初始 item/request；用于需要拦截 spider 启动阶段产生的初始请求或 item 的场景。

## Prompt

实现 spider middleware 的 process_start 钩子：定义为 async 生成器，接收上游 start 异步迭代器，使用 async for 逐项获取并 yield 允许类型的对象（item 或 request）。如需改写，可在 yield 前对单项做处理；如需透传，直接 yield 原对象。若需兼容低于 2.13 的 Scrapy 版本，额外定义同步 process_start_requests 方法返回可迭代对象。

## Objective

正确改写或透传 start 迭代输出
## Applicable Signals

- 需要拦截 spider 启动时产生的初始请求或 item
- 需要在 start 输出进入 spider 前插入自定义处理

## Contraindications

- 仅处理响应输入阶段，应使用 process_spider_input
- 仅需处理 spider 输出的 request/item 阶段，应使用其他 spider 输出钩子

## Intervention Moves

- 定义 async def process_start(self, start) 生成器
- 使用 async for 迭代上游 start 输出
- 逐项 yield 允许类型的对象（item 或 request）
- 如需兼容旧版本，补充同步 process_start_requests 方法

## Workflow Steps

- 在 spider middleware 类中定义 async def process_start(self, start)
- 使用 async for item_or_request in start 逐项获取上游输出
- 对每项按需改写或直接透传，并 yield 允许类型的对象
- 若需支持低于 2.13 的 Scrapy 版本，额外定义同步 process_start_requests(self, start, spider) 并 yield from start

## Constraints

- process_start 必须为异步生成器
- 只能 yield 与 start 相同类型的对象（item 或 request）
- 兼容旧版本时需同时提供同步 process_start_requests

## Cautions

- 改写时不要改变对象类型，避免下游处理异常
- 透传场景应保持原对象不变

## Output Contract

- async def process_start 生成器，逐项 yield 允许类型的对象；旧版本兼容时附带同步 process_start_requests。

## Example Therapist Responses

### Example 1

- Client/Input: 需要透传上游 start 输出
- Therapist/Output: async def process_start(self, start):
    async for item_or_request in start:
        yield item_or_request
- Notes: 透传示例

### Example 2

- Client/Input: 需要兼容低于 2.13 的 Scrapy 版本
- Therapist/Output: def process_start_requests(self, start, spider):
    yield from start
- Notes: 同步兼容方法

## Triggers

- 需要拦截 spider 启动时产生的初始请求或 item
- 需要在 spider 处理前改写 start 迭代输出
- 编写自定义 spider middleware 的启动阶段钩子

## Examples

### Example 1

Input:

  需要透传上游 start 输出

Output:

  async def process_start(self, start):
      async for item_or_request in start:
          yield item_or_request

Notes:

  透传示例

### Example 2

Input:

  需要兼容低于 2.13 的 Scrapy 版本

Output:

  def process_start_requests(self, start, spider):
      yield from start

Notes:

  同步兼容方法
