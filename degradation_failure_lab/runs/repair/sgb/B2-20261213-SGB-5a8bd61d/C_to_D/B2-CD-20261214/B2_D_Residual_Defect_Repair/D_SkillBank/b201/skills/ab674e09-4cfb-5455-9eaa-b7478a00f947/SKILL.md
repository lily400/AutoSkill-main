---
id: "ab674e09-4cfb-5455-9eaa-b7478a00f947"
name: "validate_call 装饰器配置"
description: "使用 @validate_call 装饰器为函数调用参数应用配置与验证，在函数入口处校验参数类型。适用于需要以装饰器方式对函数参数启用验证的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validate_call"
  - "装饰器"
  - "参数验证"
triggers:
  - "需在函数入口校验参数类型"
  - "希望以装饰器方式启用验证"
---

# validate_call 装饰器配置

使用 @validate_call 装饰器为函数调用参数应用配置与验证，在函数入口处校验参数类型。适用于需要以装饰器方式对函数参数启用验证的场景。

## Prompt

确认验证对象是函数调用参数并使用 @validate_call。validate_call 支持自定义配置。需要自定义时按源文所指的自定义配置专节核对方式；本冻结段落未给出参数名或 ConfigDict 示例，具体签名标记 UNKNOWN。模型字段使用模型配置。

## Objective

为函数调用参数应用配置与验证
## Applicable Signals

- 需在函数入口校验参数类型
- 希望以装饰器方式启用验证

## Contraindications

- 验证对象是模型字段而非函数参数

## Intervention Moves

- 使用 @validate_call 装饰器包裹目标函数
- 在函数入口处对调用参数应用配置与验证

## Workflow Steps

- 确认验证对象为函数调用参数而非模型字段
- 使用 @validate_call 装饰器包裹目标函数
- 区分默认装饰和自定义配置；需要后者时核对专节。

## Constraints

- 仅作用于函数调用参数，不用于模型字段验证

## Cautions

- 若验证对象是模型字段，应改用模型配置路径而非本技能

## Output Contract

- 输出默认装饰的函数定义或自定义配置说明。证据未确认的精确签名保留为 UNKNOWN。

## Triggers

- 需在函数入口校验参数类型
- 希望以装饰器方式启用验证
