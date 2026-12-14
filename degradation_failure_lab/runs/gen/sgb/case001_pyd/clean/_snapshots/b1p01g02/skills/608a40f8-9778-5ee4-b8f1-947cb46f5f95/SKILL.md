---
id: "608a40f8-9778-5ee4-b8f1-947cb46f5f95"
name: "Pydantic 验证上下文与信息传递"
description: "在 Pydantic 验证器中通过 ValidationInfo 读取同模型其他字段的已校验值（info.data）及调用方传入的外部上下文（info.context），以完成依赖其他字段值或外部上下文的校验。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validator"
  - "validation-info"
  - "validation-context"
  - "上下文传递"
triggers:
  - "校验依赖其他字段值"
  - "校验需要外部上下文数据"
  - "需要在验证器中读取 info.data 或 info.context"
---

# Pydantic 验证上下文与信息传递

在 Pydantic 验证器中通过 ValidationInfo 读取同模型其他字段的已校验值（info.data）及调用方传入的外部上下文（info.context），以完成依赖其他字段值或外部上下文的校验。

## Prompt

在编写 Pydantic 验证器时，若校验依赖其他字段值或外部上下文，应让验证函数接收 ValidationInfo 参数（如 info），通过 info.data 读取已校验的其他字段值，通过 info.context 读取调用方传入的上下文数据，并据此完成校验；校验失败时抛出相应验证错误。

## Objective

在验证器中正确读取验证信息与上下文
## Applicable Signals

- 校验逻辑需要访问同模型其他字段的已校验值
- 校验逻辑需要调用方提供的外部上下文数据

## Contraindications

- 校验仅依赖当前字段自身值
- 无需访问其他字段或外部上下文

## Intervention Moves

- 在验证函数签名中加入 ValidationInfo 参数
- 通过 info.data 读取其他字段值
- 通过 info.context 读取外部上下文数据
- 基于读取到的信息执行校验并在失败时抛出验证错误

## Workflow Steps

- 判断校验是否依赖其他字段值或外部上下文
- 在验证器中声明 ValidationInfo 参数
- 通过 info.data 获取其他字段值、通过 info.context 获取外部上下文
- 依据获取的信息完成校验，失败时抛出验证错误

## Constraints

- 仅在确实需要其他字段值或外部上下文时引入 ValidationInfo
- 读取的字段应确保在验证顺序中已可用

## Cautions

- 验证器执行顺序会影响 info.data 中可用的字段值
- 外部上下文需由调用方显式传入，缺失时应妥善处理

## Output Contract

- 验证器成功读取 info/context 并完成校验

## Triggers

- 校验依赖其他字段值
- 校验需要外部上下文数据
- 需要在验证器中读取 info.data 或 info.context
