---
id: "1f1adc2e-f790-5225-a75d-1f6e4f33a4cf"
name: "Spider 异步输出处理钩子"
description: "实现 process_spider_output_async 异步生成器方法，当 Spider 返回的结果为异步可迭代时，替代同步 process_spider_output 被调用，用于对 Spider 输出进行流式异步处理。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "async"
  - "process_spider_output_async"
triggers:
  - "Spider 返回异步可迭代结果"
  - "需要以异步生成器流式处理 Spider 输出"
  - "为异步 Spider 编写输出处理中间件"
examples:
  - input: "Spider 返回异步可迭代的 result"
    output: "process_spider_output_async(response, result) 作为异步生成器被调用，逐项产出 Request 或 item"
    notes: "同步可迭代结果不会触发该方法"
---

# Spider 异步输出处理钩子

实现 process_spider_output_async 异步生成器方法，当 Spider 返回的结果为异步可迭代时，替代同步 process_spider_output 被调用，用于对 Spider 输出进行流式异步处理。

## Prompt

在自定义 Spider Middleware 中定义 async 生成器方法 process_spider_output_async(response, result)。仅当 Spider 返回的 result 为异步可迭代对象时该方法才会被调用，并替代 process_spider_output。方法需以异步生成器方式逐项产出 Request 或 item 对象，保持流式处理，不要一次性收集全部结果。

## Objective

在结果为异步可迭代时以异步生成器方式处理 Spider 输出
## Applicable Signals

- Spider 的 result 为异步可迭代对象
- 需要流式处理 Spider 输出而非同步迭代

## Contraindications

- 结果为同步可迭代时应使用 process_spider_output
- 无需异步处理能力时不应引入该钩子

## Intervention Moves

- 定义 async 生成器方法 process_spider_output_async(response, result)
- 在方法内异步迭代 result 并逐项产出 Request 或 item 对象

## Workflow Steps

- 确认 Spider 输出为异步可迭代，需要异步分支处理
- 在 Spider Middleware 中定义 async 生成器 process_spider_output_async(response, result)
- 异步迭代 result，逐项产出 Request 或 item 对象
- 验证该方法在异步可迭代结果下被调用并替代 process_spider_output

## Constraints

- 方法必须为异步生成器
- 仅在 result 为异步可迭代时被调用，与同步 process_spider_output 互斥
- 产出项应为 Request 或 item 对象

## Cautions

- 若误用于同步可迭代结果，该方法不会被调用，需改用 process_spider_output

## Output Contract

- 定义可被调用的异步生成器方法 process_spider_output_async，在异步可迭代结果下正确流式产出 Request 或 item 对象。

## Example Therapist Responses

### Example 1

- Client/Input: Spider 返回异步可迭代的 result
- Therapist/Output: process_spider_output_async(response, result) 作为异步生成器被调用，逐项产出 Request 或 item
- Notes: 同步可迭代结果不会触发该方法

## Triggers

- Spider 返回异步可迭代结果
- 需要以异步生成器流式处理 Spider 输出
- 为异步 Spider 编写输出处理中间件

## Examples

### Example 1

Input:

  Spider 返回异步可迭代的 result

Output:

  process_spider_output_async(response, result) 作为异步生成器被调用，逐项产出 Request 或 item

Notes:

  同步可迭代结果不会触发该方法
