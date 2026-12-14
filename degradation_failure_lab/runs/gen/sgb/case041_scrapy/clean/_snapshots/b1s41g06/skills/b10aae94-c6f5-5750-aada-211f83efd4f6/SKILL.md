---
id: "b10aae94-c6f5-5750-aada-211f83efd4f6"
name: "下载器中间件异常处理与请求重调度"
description: "为 Scrapy Request 绑定 errback 回调，在请求处理失败（抛出异常）时接收 Failure 对象并执行自定义失败处理逻辑，可在 errback 中通过 request.meta 或 failure.request.cb_kwargs 读取上下文数据。适用于需要容错与失败分支处理的爬取流程。"
version: "0.1.1"
tags:
  - "scrapy"
  - "errback"
  - "error_handling"
  - "request"
  - "callback"
triggers:
  - "需要在下载失败时重试或重新调度请求"
  - "需要覆盖默认异常处理行为"
  - "在 process_exception() 中捕获到下载异常"
examples:
  - input: "Request(url, errback=self.handle_error)"
    output: "handle_error(failure) 接收 Failure 并执行异常处理"
    notes: "errback 默认 None，需显式传入"
---

# 下载器中间件异常处理与请求重调度

为 Scrapy Request 绑定 errback 回调，在请求处理失败（抛出异常）时接收 Failure 对象并执行自定义失败处理逻辑，可在 errback 中通过 request.meta 或 failure.request.cb_kwargs 读取上下文数据。适用于需要容错与失败分支处理的爬取流程。

## Prompt

当需要为某个 Request 定制失败处理时，在构造 Request 时传入 errback 参数（默认 None）。errback 为可调用对象，接收一个 Failure 对象。若需在 errback 中访问附加数据，可通过 Request 的 cb_kwargs 或 meta 传递，并在 errback 签名中接收。确保 errback 完成异常处理逻辑（如记录、重试决策、降级返回）。

## Objective

通过 errback 捕获并处理请求异常
## Applicable Signals

- 请求可能失败需要自定义错误处理
- 需要在异常时访问请求附加数据

## Contraindications

- 请求失败无需特殊处理时
- 异常应在中间件层统一处理时

## Intervention Moves

- 在构造 Request 时传入 errback 参数绑定失败回调
- 在 errback 中接收 Failure 对象并判断异常类型
- 从 request.meta 或 failure.request.cb_kwargs 读取附加的上下文数据用于失败处理
- 根据失败情况执行记录、重试或降级处理

## Workflow Steps

- 判断该请求是否需要自定义失败处理
- 构造 Request 时通过 errback 参数绑定失败回调函数
- 在 errback 中接收 Failure 对象并检查异常
- 从 request.meta 或 failure.request.cb_kwargs 读取所需上下文数据
- 执行相应失败处理逻辑并返回或产出结果

## Constraints

- errback 仅在请求处理抛出异常时触发，正常流程仍走 callback
- errback 接收的是 Failure 对象而非 Response
- errback 默认为 None，需显式设置

## Cautions

- 不要为无需特殊处理的请求额外绑定 errback，避免与默认重试逻辑重复
- 若异常应在中间件层统一处理，则不应在单个 Request 上重复设置 errback

## Output Contract

- errback 函数接收 Failure 对象并完成异常处理逻辑

## Example Therapist Responses

### Example 1

- Client/Input: Request(url, errback=self.handle_error)
- Therapist/Output: handle_error(failure) 接收 Failure 并执行异常处理
- Notes: errback 默认 None，需显式传入

## Triggers

- 需要在下载失败时重试或重新调度请求
- 需要覆盖默认异常处理行为
- 在 process_exception() 中捕获到下载异常

## Examples

### Example 1

Input:

  Request(url, errback=self.handle_error)

Output:

  handle_error(failure) 接收 Failure 并执行异常处理

Notes:

  errback 默认 None，需显式传入
