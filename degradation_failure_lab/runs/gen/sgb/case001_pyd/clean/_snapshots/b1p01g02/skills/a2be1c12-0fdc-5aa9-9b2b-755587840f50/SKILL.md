---
id: "a2be1c12-0fdc-5aa9-9b2b-755587840f50"
name: "Pydantic 验证错误抛出"
description: "在 Pydantic 自定义验证器中检测到非法值时，通过抛出携带可读错误信息的验证错误来拒绝输入，并向调用方报告结构化校验信息。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validation"
  - "error-raising"
  - "micro"
triggers:
  - "自定义校验检测到非法值"
  - "需要返回结构化校验错误"
---

# Pydantic 验证错误抛出

在 Pydantic 自定义验证器中检测到非法值时，通过抛出携带可读错误信息的验证错误来拒绝输入，并向调用方报告结构化校验信息。

## Prompt

当自定义验证器检测到非法值时，抛出验证错误以拒绝该输入，并携带可读的错误信息。确保校验通过时不抛出任何错误；错误信息应说明失败原因，便于调用方定位问题。

## Objective

在校验失败时正确抛出带信息的验证错误
## Applicable Signals

- 自定义验证器逻辑判定输入非法
- 需要向调用方返回结构化校验错误

## Contraindications

- 校验通过无需报错
- 输入合法时不应抛出错误

## Intervention Moves

- 在验证器内检测非法值
- 抛出携带错误信息的验证错误

## Workflow Steps

- 在自定义验证器中判断输入是否非法
- 若非法，抛出携带错误信息的验证错误
- 若合法，正常返回不做报错

## Constraints

- 仅在检测到非法值时抛出错误
- 错误信息需说明失败原因

## Cautions

- 校验通过时不得抛出错误
- 错误信息应可读且便于定位问题

## Output Contract

- 抛出包含错误信息的 ValidationError

## Triggers

- 自定义校验检测到非法值
- 需要返回结构化校验错误
