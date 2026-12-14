---
id: "d9dacbb9-6de4-5c30-b287-8d0e4f50d9da"
name: "编写 Spider 中间件钩子方法"
description: "实现 SpiderMiddleware 子类并覆写其钩子方法，用于拦截进入 spider 的响应，以及处理 spider 产出的请求与 item。当需要自定义处理 spider 输入响应或改写 spider 输出时使用。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "hook"
  - "component"
triggers:
  - "需要自定义处理进入 spider 的响应"
  - "需要改写 spider 输出的请求或 item"
  - "需要拦截 start() 输出流"
examples:
  - input: "需要遍历并透传 start 输出"
    output: "async def process_start(self, start):\n    async for item_or_request in start:\n        yield item_or_request"
    notes: "异步生成器形式"
  - input: "需要兼容 2.13 以下版本"
    output: "def process_start_requests(self, start, spider):\n    yield from start"
    notes: "同步可迭代形式"
---

# 编写 Spider 中间件钩子方法

实现 SpiderMiddleware 子类并覆写其钩子方法，用于拦截进入 spider 的响应，以及处理 spider 产出的请求与 item。当需要自定义处理 spider 输入响应或改写 spider 输出时使用。

## Prompt

实现一个可插拔的 spider 中间件组件：继承 scrapy.spidermiddlewares.SpiderMiddleware，按需覆写一个或多个钩子方法。process_start 为异步生成器，遍历并可选改写 start() 或前序中间件 process_start 的输出，可 yield 与 start() 相同类型的对象；如需兼容 2.13 以下版本，另定义同步 process_start_requests 返回可迭代对象。process_spider_input 对每个进入 spider 的响应调用，应返回 None 或抛出异常；返回 None 时 Scrapy 继续执行其余中间件直至交给 spider。仅实现所需钩子，保持组件单一职责。

## Objective

实现一个可插拔的 spider 中间件组件
## Applicable Signals

- 需要自定义处理 spider 输入响应
- 需要改写 spider 输出的请求或 item

## Contraindications

- 仅需调整已有中间件顺序或开关时，应修改 SPIDER_MIDDLEWARES 配置而非编写组件

## Intervention Moves

- 继承 SpiderMiddleware 基类
- 按需覆写 process_start 异步生成器
- 为低版本兼容补充同步 process_start_requests
- 覆写 process_spider_input 并返回 None 或抛异常

## Workflow Steps

- 确定需要拦截的环节：start 输出、spider 输入响应或 spider 输出
- 创建继承 SpiderMiddleware 的组件类
- 实现对应钩子方法，process_start 用 async for 遍历并 yield，process_spider_input 返回 None 或抛异常
- 如需兼容 2.13 以下版本，补充同步 process_start_requests
- 将组件类交由配置注册以启用

## Constraints

- process_spider_input 只能返回 None 或抛出异常
- process_start 中 yield 的对象类型须与 start() 一致
- 组件应只实现所需的钩子方法

## Cautions

- 部分中间件可能需通过特定设置启用，需查阅各自文档
- 低版本兼容需额外定义同步方法

## Output Contract

- 继承 SpiderMiddleware 并实现至少一个钩子方法的组件类

## Example Therapist Responses

### Example 1

- Client/Input: 需要遍历并透传 start 输出
- Therapist/Output: async def process_start(self, start):
    async for item_or_request in start:
        yield item_or_request
- Notes: 异步生成器形式

### Example 2

- Client/Input: 需要兼容 2.13 以下版本
- Therapist/Output: def process_start_requests(self, start, spider):
    yield from start
- Notes: 同步可迭代形式

## Triggers

- 需要自定义处理进入 spider 的响应
- 需要改写 spider 输出的请求或 item
- 需要拦截 start() 输出流

## Examples

### Example 1

Input:

  需要遍历并透传 start 输出

Output:

  async def process_start(self, start):
      async for item_or_request in start:
          yield item_or_request

Notes:

  异步生成器形式

### Example 2

Input:

  需要兼容 2.13 以下版本

Output:

  def process_start_requests(self, start, spider):
      yield from start

Notes:

  同步可迭代形式
