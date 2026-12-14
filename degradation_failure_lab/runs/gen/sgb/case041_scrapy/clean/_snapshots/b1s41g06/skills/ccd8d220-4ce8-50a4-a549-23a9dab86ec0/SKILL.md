---
id: "ccd8d220-4ce8-50a4-a549-23a9dab86ec0"
name: "Spider 输出请求处理钩子"
description: "在 spider 输出阶段对单个 request 进行过滤或改写的微技能：通过 get_processed_request 处理来自 start seeds 或 spider 输出的单个 request，返回原 request、修改后的 request 或 None 以忽略。适用于需在输出阶段过滤或改写 request 的中间件。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "request-processing"
  - "output-hook"
triggers:
  - "需要在 spider 输出阶段过滤或修改 request"
  - "需要根据 response 上下文处理 request"
  - "在自定义 spider middleware 中实现 request 处理钩子"
examples:
  - input: "来自 spider 输出的单个 request 及对应 response"
    output: "返回同一 request、修改后的 request，或 None 以忽略"
    notes: "start seeds 场景下 response 为 None"
---

# Spider 输出请求处理钩子

在 spider 输出阶段对单个 request 进行过滤或改写的微技能：通过 get_processed_request 处理来自 start seeds 或 spider 输出的单个 request，返回原 request、修改后的 request 或 None 以忽略。适用于需在输出阶段过滤或改写 request 的中间件。

## Prompt

实现或使用 get_processed_request 钩子处理单个 request：接收一个来自 start seeds 或 spider 输出的 request 及对应 response（start seeds 时为 None），返回同一 request、修改后的 request，或返回 None 以忽略该 request。仅处理 request，不处理 item。

## Objective

对单个 spider 输出 request 进行过滤或改写
## Applicable Signals

- 需要在 spider 输出阶段过滤或修改 request
- 需要根据 response 上下文处理 request

## Contraindications

- 仅需处理 item 而非 request（应使用 item 处理钩子）
- 中间件不涉及 process_spider_output 或 process_start 方法

## Intervention Moves

- 调用 get_processed_request(item=request, response=response) 处理单个 request
- 返回原 request 表示不修改
- 返回修改后的 request 表示改写
- 返回 None 表示忽略该 request

## Workflow Steps

- 确认中间件需要处理 request 而非 item
- 对每个来自 start seeds 或 spider 输出的 request 调用 get_processed_request
- 传入对应 response（start seeds 时为 None）
- 根据业务逻辑返回原 request、修改后的 request 或 None

## Constraints

- 每次调用只处理单个 request
- response 参数在 start seeds 场景下为 None
- 返回 None 即表示忽略该 request

## Cautions

- 不要将 request 处理与 item 处理混用
- 仅在中间件涉及 process_spider_output 或 process_start 时才需要该钩子

## Output Contract

- 返回处理后的 request 或 None 的 get_processed_request 实现

## Example Therapist Responses

### Example 1

- Client/Input: 来自 spider 输出的单个 request 及对应 response
- Therapist/Output: 返回同一 request、修改后的 request，或 None 以忽略
- Notes: start seeds 场景下 response 为 None

## Triggers

- 需要在 spider 输出阶段过滤或修改 request
- 需要根据 response 上下文处理 request
- 在自定义 spider middleware 中实现 request 处理钩子

## Examples

### Example 1

Input:

  来自 spider 输出的单个 request 及对应 response

Output:

  返回同一 request、修改后的 request，或 None 以忽略

Notes:

  start seeds 场景下 response 为 None
