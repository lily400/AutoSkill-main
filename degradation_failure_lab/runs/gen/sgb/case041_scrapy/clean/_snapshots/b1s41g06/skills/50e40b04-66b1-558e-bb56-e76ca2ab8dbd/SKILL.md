---
id: "50e40b04-66b1-558e-bb56-e76ca2ab8dbd"
name: "回调与 errback 异常处理绑定"
description: "为 Scrapy 请求绑定 callback 以传递附加数据，并用 errback 捕获请求处理中的异常，在 errback 中读取附加数据以区分失败请求。适用于需要在回调间共享上下文或需要捕获并处理请求失败异常的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "callback"
  - "errback"
  - "异常处理"
triggers:
  - "需要在回调间传递附加数据"
  - "需要捕获并处理请求失败异常"
  - "需要在 errback 中区分失败请求"
---

# 回调与 errback 异常处理绑定

为 Scrapy 请求绑定 callback 以传递附加数据，并用 errback 捕获请求处理中的异常，在 errback 中读取附加数据以区分失败请求。适用于需要在回调间共享上下文或需要捕获并处理请求失败异常的场景。

## Prompt

当需要为请求绑定回调并传递附加数据，或需要捕获请求处理异常时使用本技能。步骤：1) 在构造 Request 时通过 meta 传入附加数据；2) 指定 callback 处理成功响应，在回调中通过 response.meta 读取附加数据；3) 指定 errback 处理失败，在 errback 中通过 failure.request.meta 读取附加数据以区分失败请求；4) 确认 callback 与 errback 均已绑定且附加数据可被读取。若仅为一次性简单抓取且无失败处理需求，则无需绑定 errback。

## Objective

为请求配置回调数据传递与异常捕获逻辑
## Applicable Signals

- 需要在回调间传递附加数据
- 需要捕获并处理请求失败异常

## Contraindications

- 无失败处理需求的一次性简单抓取

## Intervention Moves

- 构造 Request 时通过 meta 传入附加数据
- 指定 callback 并在回调中通过 response.meta 读取附加数据
- 指定 errback 并在其中通过 failure.request.meta 读取附加数据以区分失败请求

## Workflow Steps

- 在构造 Request 时通过 meta 传入附加数据
- 指定 callback 处理成功响应，并在回调中读取附加数据
- 指定 errback 捕获请求处理异常，并在 errback 中读取附加数据以区分失败请求
- 确认 callback 与 errback 均已绑定且附加数据可被读取

## Constraints

- 附加数据应通过 meta 传递，而非依赖全局状态
- errback 中需通过 failure.request.meta 访问附加数据

## Cautions

- 仅在确有失败处理需求时绑定 errback，避免为简单抓取增加不必要的复杂度

## Output Contract

- 请求已绑定 callback 与 errback，异常被捕获且可在 errback 中读取附加数据以区分失败请求。

## Triggers

- 需要在回调间传递附加数据
- 需要捕获并处理请求失败异常
- 需要在 errback 中区分失败请求
