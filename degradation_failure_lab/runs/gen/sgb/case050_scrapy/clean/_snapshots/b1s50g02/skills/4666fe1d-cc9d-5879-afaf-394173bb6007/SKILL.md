---
id: "4666fe1d-cc9d-5879-afaf-394173bb6007"
name: "爬虫输出阶段深度初始化与转发"
description: "在 Scrapy 深度中间件的 process_spider_output 中，先对响应初始化深度元数据，再通过 super() 将爬虫输出结果向下传递，实现深度控制对爬虫输出管线的拦截与转发。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider_middleware"
  - "depth_control"
  - "output_processing"
triggers:
  - "需要将深度控制接入 process_spider_output"
  - "需要确保深度初始化先于结果转发"
  - "在深度中间件中拦截并转发爬虫输出"
examples:
  - input: "response 无 depth 元数据，result 为爬虫输出迭代器"
    output: "先初始化 response.meta['depth']=0，再 yield from super().process_spider_output(response, result) 返回结果迭代器"
    notes: "初始化先于转发"
---

# 爬虫输出阶段深度初始化与转发

在 Scrapy 深度中间件的 process_spider_output 中，先对响应初始化深度元数据，再通过 super() 将爬虫输出结果向下传递，实现深度控制对爬虫输出管线的拦截与转发。

## Prompt

当需要在爬虫输出阶段接入深度控制时，执行以下步骤：
1. 在 process_spider_output 方法中，先对传入的 response 调用 _init_depth(response)，确保深度元数据在转发前完成初始化。
2. 初始化完成后，通过 yield from super().process_spider_output(response, result) 将结果迭代器向下传递，保持中间件链的转发语义。
3. 保持方法签名为 (self, response, result, spider=None)，并保留 @_warn_spider_arg 装饰器以兼容 spider 参数。
4. 确保初始化先于转发，不得颠倒顺序或跳过初始化直接转发。

## Objective

在爬虫输出阶段正确初始化深度并转发结果
## Applicable Signals

- 需要将深度控制接入 process_spider_output
- 需要确保深度初始化先于结果转发

## Contraindications

- 不处理爬虫输出
- 无需深度初始化

## Intervention Moves

- 在 process_spider_output 中先调用 _init_depth(response)
- 通过 yield from super().process_spider_output(response, result) 转发结果
- 保留 @_warn_spider_arg 装饰器与方法签名

## Workflow Steps

- 接收 response 与 result 迭代器
- 调用 _init_depth(response) 初始化深度
- 通过 super().process_spider_output 转发结果迭代器

## Constraints

- 深度初始化必须先于结果转发
- 转发需通过 super() 保持中间件链语义
- 方法签名需兼容 spider 参数

## Cautions

- 若跳过 _init_depth 直接转发，深度元数据可能缺失
- 颠倒初始化与转发顺序会破坏深度控制

## Output Contract

- process_spider_output 返回经深度初始化后的结果迭代器

## Example Therapist Responses

### Example 1

- Client/Input: response 无 depth 元数据，result 为爬虫输出迭代器
- Therapist/Output: 先初始化 response.meta['depth']=0，再 yield from super().process_spider_output(response, result) 返回结果迭代器
- Notes: 初始化先于转发

## Triggers

- 需要将深度控制接入 process_spider_output
- 需要确保深度初始化先于结果转发
- 在深度中间件中拦截并转发爬虫输出

## Examples

### Example 1

Input:

  response 无 depth 元数据，result 为爬虫输出迭代器

Output:

  先初始化 response.meta['depth']=0，再 yield from super().process_spider_output(response, result) 返回结果迭代器

Notes:

  初始化先于转发
