---
id: "82c7e4ec-95d5-5393-9631-415514acf90d"
name: "TypeAdapter Python 对象验证"
description: "使用 TypeAdapter.validate_python 将内存中的 Python 对象按目标类型进行验证并返回类型化结果；适用于已有 Python 对象需要按 Pydantic 类型校验的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "validate_python"
  - "数据验证"
triggers:
  - "已有 Python 对象需要按目标类型校验"
  - "需要返回类型化验证结果而非原始字典"
---

# TypeAdapter Python 对象验证

使用 TypeAdapter.validate_python 将内存中的 Python 对象按目标类型进行验证并返回类型化结果；适用于已有 Python 对象需要按 Pydantic 类型校验的场景。

## Prompt

当调用方持有内存中的 Python 对象并需要按目标类型校验时，使用 TypeAdapter.validate_python 执行验证。确认输入不是 JSON 字符串或字节（此类输入应改用 validate_json）；若目标类型为 Pydantic dataclass，注意不支持 from_attributes 参数。验证成功后返回类型化的验证对象 T。

## Objective

对内存中的 Python 对象执行类型验证并返回验证后的对象
## Applicable Signals

- 输入为内存中的 Python 对象
- 需要按目标类型进行校验
- 需要类型化返回值

## Contraindications

- 输入是 JSON 字符串或字节，应改用 validate_json
- 目标类型为 Pydantic dataclass 且需要 from_attributes 行为

## Intervention Moves

- 调用 TypeAdapter.validate_python 传入待验证的 Python 对象
- 获取返回的类型化对象 T

## Workflow Steps

- 确认输入为 Python 对象而非 JSON 字符串或字节
- 确认目标类型不是需要 from_attributes 的 Pydantic dataclass
- 调用 TypeAdapter.validate_python 执行验证
- 返回验证后的类型化对象 T

## Constraints

- 仅用于 Python 对象输入
- 使用 TypeAdapter 配合 Pydantic dataclass 时不支持 from_attributes 参数

## Cautions

- JSON 字符串或字节输入应改用 validate_json，避免误用入口

## Output Contract

- 返回通过验证的类型化对象 T

## Triggers

- 已有 Python 对象需要按目标类型校验
- 需要返回类型化验证结果而非原始字典
