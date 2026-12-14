---
id: "f7858b6c-7b63-564e-ba37-7d2eb2e73400"
name: "Scrapy 回调与 errback 路由规则"
description: "说明 Scrapy Request 的 callback 取值语义（可调用对象、None 默认 parse、NO_CALLBACK）以及非 2xx 响应默认由 HttpErrorMiddleware 抛异常转入 errback 的路由规则。用于配置请求回调或理解异常响应处理路径时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "callback"
  - "errback"
  - "httperror"
triggers:
  - "需要指定或理解 Request 的 callback 行为"
  - "需要处理非 2xx 响应或异常"
  - "配置请求回调或 errback"
---

# Scrapy 回调与 errback 路由规则

说明 Scrapy Request 的 callback 取值语义（可调用对象、None 默认 parse、NO_CALLBACK）以及非 2xx 响应默认由 HttpErrorMiddleware 抛异常转入 errback 的路由规则。用于配置请求回调或理解异常响应处理路径时。

## Prompt

当需要指定或理解 Scrapy Request 的 callback 行为，或需要处理非 2xx 响应与异常时，依据以下规则给出路由结论：
1. callback 可为任意可调用对象；
2. callback 为 None（默认）时使用 spider 的 parse() 方法；
3. callback 为 NO_CALLBACK() 时表示不使用回调；
4. 非 2xx 响应默认由 HttpErrorMiddleware 抛出异常，并转入 errback 处理。
输出应明确 callback 取值语义及异常响应转入 errback 的路由结论。

## Objective

正确路由请求的 callback 与 errback 处理路径
## Applicable Signals

- 需要指定或理解 Request 的 callback 行为
- 需要处理非 2xx 响应或异常

## Contraindications

- 与请求回调无关的解析逻辑

## Intervention Moves

- 确认 callback 取值类型（可调用对象 / None / NO_CALLBACK）
- 说明 None 默认使用 spider 的 parse()
- 说明 NO_CALLBACK() 表示不使用回调
- 说明非 2xx 响应由 HttpErrorMiddleware 抛异常转入 errback

## Workflow Steps

- 识别 callback 取值类型
- 按取值语义确定响应处理路径
- 对非 2xx 响应确认是否转入 errback

## Constraints

- callback 为 None 时使用 spider 的 parse() 方法
- callback 为 NO_CALLBACK() 时不使用回调
- 非 2xx 响应默认由 HttpErrorMiddleware 抛异常并转入 errback

## Cautions

- HttpErrorMiddleware 对非 2xx 响应的处理为默认行为，需注意其将响应转为异常

## Output Contract

- 明确 callback 取值语义及异常响应转入 errback 的路由结论

## Triggers

- 需要指定或理解 Request 的 callback 行为
- 需要处理非 2xx 响应或异常
- 配置请求回调或 errback
