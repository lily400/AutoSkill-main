---
id: "52ba062e-5525-5e2f-9683-d1ed5c9020d3"
name: "启用并排序下载器中间件"
description: "通过 DOWNLOADER_MIDDLEWARES 设置注册下载器中间件并指定其执行顺序，可用 None 禁用内置中间件。适用于需要全局改变请求/响应处理链的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "downloader-middleware"
  - "settings"
  - "middleware-configuration"
triggers:
  - "需要启用自定义下载器中间件"
  - "需要调整或禁用内置下载器中间件顺序"
examples:
  - input: "启用自定义下载器中间件"
    output: "DOWNLOADER_MIDDLEWARES = {\n    \"myproject.middlewares.CustomDownloaderMiddleware\": 543,\n}"
  - input: "启用自定义中间件并禁用内置 UserAgentMiddleware"
    output: "DOWNLOADER_MIDDLEWARES = {\n    \"myproject.middlewares.CustomDownloaderMiddleware\": 543,\n    \"scrapy.downloadermiddlewares.useragent.UserAgentMiddleware\": None,\n}"
---

# 启用并排序下载器中间件

通过 DOWNLOADER_MIDDLEWARES 设置注册下载器中间件并指定其执行顺序，可用 None 禁用内置中间件。适用于需要全局改变请求/响应处理链的场景。

## Prompt

当需要启用自定义下载器中间件或调整/禁用内置下载器中间件顺序时，编辑 DOWNLOADER_MIDDLEWARES 设置：以中间件类路径为键、以顺序数值为值注册组件；如需禁用某个内置中间件，将其值设为 None。注册后确认某些中间件是否还需通过其专用设置单独启用，并查阅对应中间件文档。

## Objective

正确注册下载器中间件并控制其在处理链中的顺序
## Applicable Signals

- 需要启用自定义下载器中间件
- 需要调整或禁用内置下载器中间件顺序

## Contraindications

- 中间件需通过其他专用设置单独启用时未查阅其文档

## Intervention Moves

- 在 DOWNLOADER_MIDDLEWARES 中以类路径为键、顺序数值为值添加中间件
- 将内置中间件的值设为 None 以禁用
- 确认中间件是否需通过专用设置单独启用

## Workflow Steps

- 确定要启用的中间件类路径及其期望顺序
- 在 DOWNLOADER_MIDDLEWARES 字典中添加类路径与顺序数值
- 如需禁用内置中间件，将其值设为 None
- 查阅各中间件文档，确认是否还需通过专用设置单独启用
- 验证中间件按预期顺序生效

## Constraints

- DOWNLOADER_MIDDLEWARES 为字典，键为中间件类路径，值为中间件顺序
- 禁用内置中间件时其值设为 None

## Cautions

- 部分中间件可能需通过特定设置单独启用，需查阅各自文档

## Output Contract

- DOWNLOADER_MIDDLEWARES 字典配置完成，中间件按预期顺序生效

## Example Therapist Responses

### Example 1

- Client/Input: 启用自定义下载器中间件
- Therapist/Output: DOWNLOADER_MIDDLEWARES = {
    "myproject.middlewares.CustomDownloaderMiddleware": 543,
}

### Example 2

- Client/Input: 启用自定义中间件并禁用内置 UserAgentMiddleware
- Therapist/Output: DOWNLOADER_MIDDLEWARES = {
    "myproject.middlewares.CustomDownloaderMiddleware": 543,
    "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": None,
}

## Triggers

- 需要启用自定义下载器中间件
- 需要调整或禁用内置下载器中间件顺序

## Examples

### Example 1

Input:

  启用自定义下载器中间件

Output:

  DOWNLOADER_MIDDLEWARES = {
      "myproject.middlewares.CustomDownloaderMiddleware": 543,
  }

### Example 2

Input:

  启用自定义中间件并禁用内置 UserAgentMiddleware

Output:

  DOWNLOADER_MIDDLEWARES = {
      "myproject.middlewares.CustomDownloaderMiddleware": 543,
      "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": None,
  }
