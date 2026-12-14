---
id: "48a4efc4-97ba-5fd5-a699-9e10f850c353"
name: "Spider 异常处理中间件钩子"
description: "实现 Scrapy Spider 中间件的 process_spider_exception 钩子，在 Spider 或前序中间件的 process_spider_output 抛出异常时被调用，用于决定继续传播异常还是返回可迭代结果接管后续输出管线。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "exception-handling"
  - "process_spider_exception"
triggers:
  - "Spider 或前序 process_spider_output 抛出异常"
  - "需要从异常中恢复并继续产出 Request/item"
examples:
  - input: "Spider 的 process_spider_output 抛出异常，中间件希望让异常继续传播"
    output: "process_spider_exception 返回 None，异常继续沿后续中间件传播至引擎并被记录丢弃"
  - input: "Spider 的 process_spider_output 抛出异常，中间件希望恢复并继续产出"
    output: "process_spider_exception 返回 Request/item 的可迭代对象，从下一个中间件开始进入 process_spider_output 管线"
---

# Spider 异常处理中间件钩子

实现 Scrapy Spider 中间件的 process_spider_exception 钩子，在 Spider 或前序中间件的 process_spider_output 抛出异常时被调用，用于决定继续传播异常还是返回可迭代结果接管后续输出管线。

## Prompt

当 Spider 或前序中间件的 process_spider_output 抛出异常时，实现 process_spider_exception(response, exception) 钩子：若返回 None，Scrapy 继续沿后续中间件传播该异常，直至到达引擎并被记录丢弃；若返回 Request 或 item 的可迭代对象，则从下一个 Spider 中间件开始进入 process_spider_output 管线，且不再调用其他 process_spider_exception。根据是否需要恢复输出选择返回值。

## Objective

在 Spider 输出阶段捕获异常并决定继续传播或恢复输出
## Applicable Signals

- Spider 或前序 process_spider_output 抛出异常
- 需要从异常中恢复并继续产出 Request/item

## Contraindications

- 无异常发生
- 希望异常直接到达引擎并被记录丢弃

## Intervention Moves

- 实现 process_spider_exception(response, exception) 钩子
- 返回 None 以继续传播异常
- 返回 Request 或 item 的可迭代对象以接管输出管线

## Workflow Steps

- 在 Spider 中间件中定义 process_spider_exception(response, exception)
- 判断是否需要恢复输出：若不需要则返回 None，让异常继续沿后续中间件传播至引擎并被记录丢弃
- 若需要恢复，则返回 Request 或 item 的可迭代对象，从下一个 Spider 中间件开始进入 process_spider_output 管线，且不再调用其他 process_spider_exception

## Constraints

- 返回 None 时异常继续传播，直至无中间件剩余并到达引擎
- 返回可迭代结果时不再调用其他 process_spider_exception
- 返回的可迭代对象应包含 Request 或 item 对象

## Cautions

- 返回可迭代结果会接管输出管线，需确保产出对象类型正确

## Output Contract

- 返回 None 以继续传播异常，或返回可迭代结果以接管输出管线

## Example Therapist Responses

### Example 1

- Client/Input: Spider 的 process_spider_output 抛出异常，中间件希望让异常继续传播
- Therapist/Output: process_spider_exception 返回 None，异常继续沿后续中间件传播至引擎并被记录丢弃

### Example 2

- Client/Input: Spider 的 process_spider_output 抛出异常，中间件希望恢复并继续产出
- Therapist/Output: process_spider_exception 返回 Request/item 的可迭代对象，从下一个中间件开始进入 process_spider_output 管线

## Triggers

- Spider 或前序 process_spider_output 抛出异常
- 需要从异常中恢复并继续产出 Request/item

## Examples

### Example 1

Input:

  Spider 的 process_spider_output 抛出异常，中间件希望让异常继续传播

Output:

  process_spider_exception 返回 None，异常继续沿后续中间件传播至引擎并被记录丢弃

### Example 2

Input:

  Spider 的 process_spider_output 抛出异常，中间件希望恢复并继续产出

Output:

  process_spider_exception 返回 Request/item 的可迭代对象，从下一个中间件开始进入 process_spider_output 管线
