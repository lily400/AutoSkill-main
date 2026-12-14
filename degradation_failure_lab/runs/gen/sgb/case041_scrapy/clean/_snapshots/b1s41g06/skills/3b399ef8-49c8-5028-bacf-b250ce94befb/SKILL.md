---
id: "3b399ef8-49c8-5028-bacf-b250ce94befb"
name: "实现 process_request 钩子"
description: "编写下载器中间件的 process_request 方法，按约定返回 None、Request、Response 或抛出 IgnoreRequest，以在请求阶段拦截、改写或短路请求。适用于需要在请求发出前修改或拦截请求、或需要重定向/重新调度请求的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "downloader-middleware"
  - "process_request"
  - "hook"
triggers:
  - "需要在请求发出前修改或拦截请求"
  - "需要重定向或重新调度请求"
  - "需要在请求阶段短路请求处理"
---

# 实现 process_request 钩子

编写下载器中间件的 process_request 方法，按约定返回 None、Request、Response 或抛出 IgnoreRequest，以在请求阶段拦截、改写或短路请求。适用于需要在请求发出前修改或拦截请求、或需要重定向/重新调度请求的场景。

## Prompt

实现下载器中间件的 process_request 方法。该方法对每个经过下载器中间件的请求调用，可定义为协程函数（async def）。根据目标选择返回值：返回 None 表示继续处理该请求并执行后续中间件直至下载器处理器；返回 Request 对象表示停止调用后续 process_request 并重新调度该请求，新请求完成后对下载响应调用相应中间件链；返回 Response 对象表示短路请求处理；抛出 IgnoreRequest 表示忽略该请求。确保返回值类型符合契约，行为与预期一致。

## Objective

在请求阶段按契约处理或改写请求
## Applicable Signals

- 需要在请求发出前修改或拦截请求
- 需要重定向或重新调度请求

## Contraindications

- 仅需处理响应阶段逻辑

## Intervention Moves

- 定义 process_request(request) 方法，可选用 async def
- 返回 None 以继续处理请求
- 返回 Request 对象以停止后续 process_request 并重新调度该请求
- 返回 Response 对象以短路请求处理
- 抛出 IgnoreRequest 以忽略该请求

## Workflow Steps

- 确认目标：修改、拦截、重定向或短路请求
- 在中间件组件中定义 process_request(request) 方法
- 按契约选择返回值：None、Request、Response 或抛出 IgnoreRequest
- 验证返回值类型与行为符合预期

## Constraints

- process_request 只能返回 None、Request、Response 或抛出 IgnoreRequest
- 返回 Request 时会停止调用后续 process_request 并重新调度该请求

## Cautions

- 返回 Request 后，新请求完成时会对下载响应调用相应中间件链，需注意链式行为

## Output Contract

- process_request 返回 None/Request/Response 或抛出 IgnoreRequest，行为符合预期

## Triggers

- 需要在请求发出前修改或拦截请求
- 需要重定向或重新调度请求
- 需要在请求阶段短路请求处理
