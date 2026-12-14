---
id: "4d7304d9-f4f5-5b2f-8f7e-a5dd9f88761e"
name: "自定义 Spider 中间件基类实现"
description: "使用 BaseSpiderMiddleware 基类简化含异步 process_spider_output() 或 process_start() 的 spider 中间件实现，减少样板代码。适用于编写通用 spider 中间件且需要异步输出或启动处理逻辑时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "base-class"
  - "async"
triggers:
  - "需要实现异步 process_spider_output()"
  - "需要实现异步 process_start()"
  - "希望减少通用 spider 中间件的样板代码"
examples:
  - input: "需要编写含异步 process_spider_output() 的通用 spider 中间件"
    output: "继承 BaseSpiderMiddleware，在异步方法中对每个 item 调用 get_processed_item(item, response) 并返回处理结果或 None"
    notes: "基类为可选，仅简化样板代码"
---

# 自定义 Spider 中间件基类实现

使用 BaseSpiderMiddleware 基类简化含异步 process_spider_output() 或 process_start() 的 spider 中间件实现，减少样板代码。适用于编写通用 spider 中间件且需要异步输出或启动处理逻辑时。

## Prompt

当需要编写含异步 process_spider_output() 或 process_start() 的 spider 中间件时，继承 scrapy.spidermiddlewares.base.BaseSpiderMiddleware，利用其辅助方法处理单个 item/request：对每个输出项调用 get_processed_item(item, response) 或对应 request 处理方法，返回相同或不同的对象，或返回 None 以忽略该项。若中间件不包含这两个方法，则无需使用该基类。

## Objective

用基类辅助方法简化异步 spider 中间件实现
## Applicable Signals

- 中间件需处理异步 spider 输出
- 中间件需处理 start seeds 的启动逻辑
- 存在大量重复样板代码需要简化

## Contraindications

- 中间件不包含 process_spider_output() 或 process_start() 方法
- 仅需同步简单处理、无需基类辅助的场景

## Intervention Moves

- 继承 BaseSpiderMiddleware 基类
- 在异步方法中逐项调用 get_processed_item 等辅助方法
- 对每个 item/request 返回原对象、替换对象或 None 以忽略

## Workflow Steps

- 确认中间件包含异步 process_spider_output() 或 process_start() 方法
- 继承 scrapy.spidermiddlewares.base.BaseSpiderMiddleware
- 在处理方法中对单个 item 调用 get_processed_item(item, response)，对单个 request 调用对应处理方法
- 根据业务返回相同或不同的对象，或返回 None 忽略该项
- 验证异步输出与启动种子处理行为正确

## Constraints

- 基类为可选，非必需
- 辅助方法按单个 item/request 调用，response 对 start seeds 为 None

## Cautions

- 返回 None 会忽略该项，需确认符合预期
- 仅对含异步输出或启动方法的中间件使用基类

## Output Contract

- 一个继承 BaseSpiderMiddleware 并正确实现异步处理方法的中间件类

## Example Therapist Responses

### Example 1

- Client/Input: 需要编写含异步 process_spider_output() 的通用 spider 中间件
- Therapist/Output: 继承 BaseSpiderMiddleware，在异步方法中对每个 item 调用 get_processed_item(item, response) 并返回处理结果或 None
- Notes: 基类为可选，仅简化样板代码

## Triggers

- 需要实现异步 process_spider_output()
- 需要实现异步 process_start()
- 希望减少通用 spider 中间件的样板代码

## Examples

### Example 1

Input:

  需要编写含异步 process_spider_output() 的通用 spider 中间件

Output:

  继承 BaseSpiderMiddleware，在异步方法中对每个 item 调用 get_processed_item(item, response) 并返回处理结果或 None

Notes:

  基类为可选，仅简化样板代码
