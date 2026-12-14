---
id: "5218fe16-8226-57c8-8f13-41120a185d94"
name: "Pydantic 验证器错误抛出与上下文读取"
description: "在 Pydantic 验证器内部按规范抛出验证错误，并通过 ValidationInfo 读取已校验数据与校验上下文，以支持自定义错误信息或依赖上下文的校验逻辑。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validator"
  - "error-handling"
  - "validation-context"
triggers:
  - "需要自定义验证失败的错误信息"
  - "校验逻辑需要访问 ValidationInfo"
  - "校验逻辑需要读取已校验数据或 context"
---

# Pydantic 验证器错误抛出与上下文读取

在 Pydantic 验证器内部按规范抛出验证错误，并通过 ValidationInfo 读取已校验数据与校验上下文，以支持自定义错误信息或依赖上下文的校验逻辑。

## Prompt

在编写 Pydantic 验证器时，若需要自定义验证失败的错误信息，或校验逻辑需要访问 ValidationInfo、已校验数据或 context，则：1) 判断校验失败条件；2) 在验证器内使用 Pydantic 提供的错误抛出机制表达失败，并给出清晰指向失败原因的错误信息；3) 如需上下文，通过 ValidationInfo 参数读取 info.data（已校验数据）与 info.context（校验上下文）。仅做验证器内部的错误抛出与上下文读取这一单一动作，不涉及验证器模式选择等其他动作。

## Objective

在验证器中规范抛出错误并正确获取校验上下文
## Applicable Signals

- 验证器需要返回自定义错误信息
- 校验函数需要访问 ValidationInfo、已校验数据或 context

## Contraindications

- 无需自定义错误或上下文时不必引入该动作

## Intervention Moves

- 在验证器内抛出验证错误以表达校验失败
- 通过 ValidationInfo 读取已校验数据与校验上下文

## Workflow Steps

- 判断校验失败条件
- 在验证器中抛出验证错误并给出清晰错误信息
- 如需上下文，通过 ValidationInfo 读取 data 或 context

## Constraints

- 仅聚焦验证器内部的错误抛出与上下文读取
- 不扩展到验证器模式选择等其他动作

## Cautions

- 错误信息应清晰指向失败原因
- 仅在确有需要时读取上下文，避免过度依赖

## Output Contract

- 验证器正确抛出错误并读取所需上下文信息

## Triggers

- 需要自定义验证失败的错误信息
- 校验逻辑需要访问 ValidationInfo
- 校验逻辑需要读取已校验数据或 context
