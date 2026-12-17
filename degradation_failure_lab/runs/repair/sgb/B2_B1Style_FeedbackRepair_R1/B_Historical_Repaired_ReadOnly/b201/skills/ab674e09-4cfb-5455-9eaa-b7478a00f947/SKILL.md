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

当需要在函数入口处校验参数类型、且希望以装饰器方式启用验证时，使用 @validate_call 装饰器包裹目标函数。确认验证对象是函数调用参数而非模型字段；若验证对象是模型字段，应改用模型配置路径而非本技能。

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
- 在函数入口处对调用参数应用配置与验证

## Constraints

- 仅作用于函数调用参数，不用于模型字段验证

## Cautions

- 若验证对象是模型字段，应改用模型配置路径而非本技能

## Output Contract

- 带 @validate_call 装饰的函数定义

## Triggers

- 需在函数入口校验参数类型
- 希望以装饰器方式启用验证
