---
id: "d8438a5d-93c6-5081-9b00-3a8b71c90657"
name: "Scrapy 深度中间件初始化与深度基线设置"
description: "在 Scrapy DepthMiddleware 中初始化 maxdepth、stats、verbose_stats、prio 参数，并在响应处理入口为响应建立 depth=0 的深度基线，可选递增 request_depth_count/0 统计。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider_middleware"
  - "depth_control"
  - "initialization"
triggers:
  - "需要实现或配置 DepthMiddleware"
  - "需要为响应设置初始 depth 元数据"
---

# Scrapy 深度中间件初始化与深度基线设置

在 Scrapy DepthMiddleware 中初始化 maxdepth、stats、verbose_stats、prio 参数，并在响应处理入口为响应建立 depth=0 的深度基线，可选递增 request_depth_count/0 统计。

## Prompt

实现或配置 Scrapy 深度中间件时，先完成参数初始化：在 __init__ 中保存 maxdepth、stats、verbose_stats、prio 到实例属性。随后在 process_spider_output 入口调用 _init_depth(response)：若 response.meta 中不存在 "depth"，则将其设为 0 作为深度基线；当 verbose_stats 为真时，对 request_depth_count/0 统计计数加一。避免覆盖已存在的 depth 元数据。

## Objective

正确初始化深度中间件参数并为响应建立深度基线
## Applicable Signals

- 需要实现或配置 DepthMiddleware
- 需要为响应设置初始 depth 元数据

## Contraindications

- 不涉及爬取深度控制
- 仅需处理非深度相关的中间件逻辑

## Intervention Moves

- 在 __init__ 中保存 maxdepth、stats、verbose_stats、prio 属性
- 在 process_spider_output 入口调用 _init_depth(response)
- 若 response.meta 无 "depth" 则设为 0
- verbose_stats 为真时对 request_depth_count/0 计数加一

## Workflow Steps

- 初始化中间件实例属性：maxdepth、stats、verbose_stats、prio
- 在响应处理入口调用深度初始化逻辑
- 检查 response.meta 是否已有 "depth"，若无则设为 0
- 若 verbose_stats 为真，递增 request_depth_count/0 统计

## Constraints

- 仅在 response.meta 中不存在 "depth" 时设置基线为 0
- 统计计数仅在 verbose_stats 为真时执行

## Cautions

- 避免覆盖已存在的 depth 元数据

## Output Contract

- 中间件实例具备 maxdepth/stats/verbose_stats/prio 属性，响应 meta 含 depth=0

## Triggers

- 需要实现或配置 DepthMiddleware
- 需要为响应设置初始 depth 元数据

`DEPTH_LIMIT` 默认值为 `0`，表示不施加深度上限。后续请求的深度为当前响应深度加一。只有配置的最大深度非零且新请求的深度超过该上限，深度中间件才拒绝该请求。
