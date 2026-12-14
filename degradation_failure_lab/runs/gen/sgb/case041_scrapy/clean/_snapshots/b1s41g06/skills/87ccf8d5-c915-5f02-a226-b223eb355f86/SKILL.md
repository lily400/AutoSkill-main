---
id: "87ccf8d5-c915-5f02-a226-b223eb355f86"
name: "Spider 输出项处理钩子"
description: "在 spider 中间件中通过 get_processed_item 对来自 start seeds 或 spider 输出的单个 item 进行处理，返回原 item、修改后的 item 或 None 以忽略。适用于需要在输出阶段过滤或改写 item 的中间件。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "item-processing"
  - "output-hook"
triggers:
  - "需要在 spider 输出阶段过滤或修改 item"
  - "需要根据 response 上下文处理 item"
  - "在自定义 spider 中间件中实现 item 处理逻辑"
examples:
  - input: "spider 输出一个 item 及对应 response"
    output: "返回同一 item、改写后的 item，或 None 以忽略"
    notes: "start seeds 场景下 response 为 None"
---

# Spider 输出项处理钩子

在 spider 中间件中通过 get_processed_item 对来自 start seeds 或 spider 输出的单个 item 进行处理，返回原 item、修改后的 item 或 None 以忽略。适用于需要在输出阶段过滤或改写 item 的中间件。

## Prompt

实现或使用 get_processed_item(item, response) 钩子处理单个 spider 输出 item：接收 item 与对应 response（start seeds 时为 None），返回同一 item、改写后的 item，或返回 None 以忽略该 item。仅处理 item，不处理 request。

## Objective

对单个 spider 输出 item 进行过滤或改写
## Applicable Signals

- 需要在 spider 输出阶段过滤或修改 item
- 需要根据 response 上下文处理 item

## Contraindications

- 仅需处理 request 而非 item
- 中间件不涉及 process_spider_output 或 process_start 方法

## Intervention Moves

- 调用 get_processed_item(item, response) 处理单个 item
- 根据 response 上下文决定保留、改写或忽略 item
- 返回原 item、修改后的 item 或 None

## Workflow Steps

- 确认中间件需要处理 spider 输出 item
- 实现 get_processed_item(item, response) 方法
- 对每个 item 返回原 item、改写后的 item 或 None 以忽略
- 在 start seeds 场景下将 response 视为 None

## Constraints

- get_processed_item 仅处理 item，不处理 request
- 返回值必须为 item 对象或 None

## Cautions

- BaseSpiderMiddleware 为可选基类，仅在需要异步 process_spider_output 或 process_start 辅助方法时使用

## Output Contract

- 返回处理后的 item 或 None 的 get_processed_item 实现

## Example Therapist Responses

### Example 1

- Client/Input: spider 输出一个 item 及对应 response
- Therapist/Output: 返回同一 item、改写后的 item，或 None 以忽略
- Notes: start seeds 场景下 response 为 None

## Triggers

- 需要在 spider 输出阶段过滤或修改 item
- 需要根据 response 上下文处理 item
- 在自定义 spider 中间件中实现 item 处理逻辑

## Examples

### Example 1

Input:

  spider 输出一个 item 及对应 response

Output:

  返回同一 item、改写后的 item，或 None 以忽略

Notes:

  start seeds 场景下 response 为 None
