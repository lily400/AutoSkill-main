---
id: "bd4fb4d4-c76d-523e-ad27-cb2ad7acc263"
name: "Spider 输出处理中间件钩子"
description: "实现 process_spider_output 钩子，在 Spider 处理完响应后拦截并转换其返回的 Request 与 item 可迭代结果，用于在输出进入后续中间件前统一改写、过滤或补充请求/条目。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "process_spider_output"
  - "hook_interception"
triggers:
  - "需要在 Spider 输出进入后续中间件前改写或过滤结果"
  - "需要基于响应上下文调整 Spider 产出的 Request 或 item"
  - "需要为 Spider 输出统一补充请求或条目"
examples:
  - input: "Spider 处理完响应后返回若干 Request 与 item 的可迭代结果"
    output: "process_spider_output 基于 response 上下文改写或过滤后，返回合法的 Request/item 可迭代结果"
    notes: "若 result 为异步可迭代对象，则由 process_spider_output_async 异步生成器替代处理"
---

# Spider 输出处理中间件钩子

实现 process_spider_output 钩子，在 Spider 处理完响应后拦截并转换其返回的 Request 与 item 可迭代结果，用于在输出进入后续中间件前统一改写、过滤或补充请求/条目。

## Prompt

在自定义 spider middleware 中实现 process_spider_output(response, result)：接收 Spider 处理响应后返回的结果，返回一个由 Request 对象和 item 对象组成的可迭代结果。基于 response 上下文对 result 进行改写、过滤或补充，确保返回值始终是合法的 Request/item 可迭代对象。若结果可能是异步可迭代对象，需另行定义异步生成器 process_spider_output_async 以替代本方法。

## Objective

在 Spider 输出阶段拦截并返回合法的 Request/item 可迭代对象
## Applicable Signals

- Spider 已处理完响应并产生输出结果
- 需要在输出进入后续 spider middleware 前进行变换
- 需要依据 response 上下文调整 Request 或 item

## Contraindications

- 仅需处理请求发送前逻辑（应使用 downloader middleware）
- 无需对 Spider 输出做任何变换
- 需要处理 Spider 或上游中间件抛出的异常（应使用 process_spider_exception）

## Intervention Moves

- 实现 process_spider_output(response, result) 方法
- 遍历并基于 response 上下文改写、过滤或补充 result 中的 Request 与 item
- 返回合法的 Request/item 可迭代结果
- 当 result 为异步可迭代对象时，改用异步生成器 process_spider_output_async

## Workflow Steps

- 确认变换需求发生在 Spider 输出阶段而非请求发送阶段
- 在 spider middleware 中定义 process_spider_output(response, result)
- 基于 response 上下文对 result 中的 Request 与 item 进行改写、过滤或补充
- 返回由 Request 对象和 item 对象组成的可迭代结果
- 若 result 可能为异步可迭代对象，定义异步生成器 process_spider_output_async(response, result) 以替代同步方法

## Constraints

- process_spider_output 必须返回 Request 对象和 item 对象的可迭代结果
- process_spider_output_async 若定义，必须为异步生成器，并在 result 为异步可迭代对象时替代 process_spider_output 被调用

## Cautions

- 不要将输出变换逻辑与异常处理逻辑混在同一钩子中
- 返回非 Request/item 的可迭代内容会破坏后续管线处理

## Output Contract

- 返回一个由 Request 对象和 item 对象组成的可迭代结果

## Example Therapist Responses

### Example 1

- Client/Input: Spider 处理完响应后返回若干 Request 与 item 的可迭代结果
- Therapist/Output: process_spider_output 基于 response 上下文改写或过滤后，返回合法的 Request/item 可迭代结果
- Notes: 若 result 为异步可迭代对象，则由 process_spider_output_async 异步生成器替代处理

## Triggers

- 需要在 Spider 输出进入后续中间件前改写或过滤结果
- 需要基于响应上下文调整 Spider 产出的 Request 或 item
- 需要为 Spider 输出统一补充请求或条目

## Examples

### Example 1

Input:

  Spider 处理完响应后返回若干 Request 与 item 的可迭代结果

Output:

  process_spider_output 基于 response 上下文改写或过滤后，返回合法的 Request/item 可迭代结果

Notes:

  若 result 为异步可迭代对象，则由 process_spider_output_async 异步生成器替代处理
