---
id: "06b18358-f059-5fcd-95a0-6ced2de68ee0"
name: "启用并排序 Spider 中间件"
description: "通过 SPIDER_MIDDLEWARES 设置注册自定义 spider 中间件并指定顺序值，或用 None 禁用内置中间件，从而控制响应、请求与 item 的处理链。适用于需要接入自定义 spider 中间件或覆盖/禁用内置中间件的配置场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "spider-middleware"
  - "settings"
  - "middleware-configuration"
triggers:
  - "需要接入自定义 spider 中间件"
  - "需要覆盖或禁用内置 spider 中间件"
  - "需要调整 spider 中间件处理链顺序"
examples:
  - input: "需要接入自定义 spider 中间件"
    output: "SPIDER_MIDDLEWARES = {\n    \"myproject.middlewares.CustomSpiderMiddleware\": 543,\n}"
  - input: "需要用自定义中间件替换内置 RefererMiddleware"
    output: "SPIDER_MIDDLEWARES = {\n    \"scrapy.spidermiddlewares.referer.RefererMiddleware\": None,\n    \"myproject.middlewares.CustomRefererSpiderMiddleware\": 700,\n}"
---

# 启用并排序 Spider 中间件

通过 SPIDER_MIDDLEWARES 设置注册自定义 spider 中间件并指定顺序值，或用 None 禁用内置中间件，从而控制响应、请求与 item 的处理链。适用于需要接入自定义 spider 中间件或覆盖/禁用内置中间件的配置场景。

## Prompt

在 Scrapy 项目的 settings 中配置 SPIDER_MIDDLEWARES 字典：键为中间件类的完整路径，值为整数顺序号；如需禁用内置中间件，将其路径映射为 None。若用自定义中间件替换内置中间件，先禁用内置项再以合适顺序号注册自定义项。配置完成后确认某些中间件是否还需通过专属设置单独开启，并查阅对应中间件文档。

## Objective

正确注册、排序或禁用 spider 中间件组件
## Applicable Signals

- 需要接入自定义 spider 中间件
- 需要覆盖或禁用内置 spider 中间件
- 需要调整 spider 中间件处理链顺序

## Contraindications

- 中间件还需通过专属设置单独开启时未查阅其文档
- 仅需编写中间件方法实现而非配置装配时

## Intervention Moves

- 在 SPIDER_MIDDLEWARES 中以类路径为键、顺序号为值注册中间件
- 将内置中间件路径映射为 None 以禁用
- 先禁用内置中间件再以合适顺序号注册自定义替代项
- 检查中间件是否还需通过专属设置单独开启

## Workflow Steps

- 确定要接入或替换的 spider 中间件类路径
- 在 SPIDER_MIDDLEWARES 字典中添加类路径与整数顺序号
- 如需禁用内置中间件，将其路径值设为 None
- 如需替换内置中间件，先禁用内置项再注册自定义项并设定顺序
- 查阅各中间件文档，确认是否还需通过专属设置单独开启

## Constraints

- SPIDER_MIDDLEWARES 为字典，键为中间件类路径，值为顺序号或 None
- 禁用内置中间件必须显式设为 None

## Cautions

- 部分中间件可能需通过专属设置单独开启，配置前应查阅其文档

## Output Contract

- SPIDER_MIDDLEWARES 配置字典，含类路径与顺序值或 None

## Example Therapist Responses

### Example 1

- Client/Input: 需要接入自定义 spider 中间件
- Therapist/Output: SPIDER_MIDDLEWARES = {
    "myproject.middlewares.CustomSpiderMiddleware": 543,
}

### Example 2

- Client/Input: 需要用自定义中间件替换内置 RefererMiddleware
- Therapist/Output: SPIDER_MIDDLEWARES = {
    "scrapy.spidermiddlewares.referer.RefererMiddleware": None,
    "myproject.middlewares.CustomRefererSpiderMiddleware": 700,
}

## Triggers

- 需要接入自定义 spider 中间件
- 需要覆盖或禁用内置 spider 中间件
- 需要调整 spider 中间件处理链顺序

## Examples

### Example 1

Input:

  需要接入自定义 spider 中间件

Output:

  SPIDER_MIDDLEWARES = {
      "myproject.middlewares.CustomSpiderMiddleware": 543,
  }

### Example 2

Input:

  需要用自定义中间件替换内置 RefererMiddleware

Output:

  SPIDER_MIDDLEWARES = {
      "scrapy.spidermiddlewares.referer.RefererMiddleware": None,
      "myproject.middlewares.CustomRefererSpiderMiddleware": 700,
  }
