---
id: "e7e08134-bb07-58a9-8953-7e010a984bb5"
name: "TypeAdapter JSON 验证"
description: "使用 TypeAdapter.validate_json 对 JSON 字符串或字节按目标类型进行解析与验证，返回类型化对象。适用于原始 JSON 载荷需要校验的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "validate_json"
  - "JSON验证"
triggers:
  - "输入为 JSON 字符串或 bytes 需要校验"
  - "需要将 JSON 载荷直接转为类型化对象"
---

# TypeAdapter JSON 验证

使用 TypeAdapter.validate_json 对 JSON 字符串或字节按目标类型进行解析与验证，返回类型化对象。适用于原始 JSON 载荷需要校验的场景。

## Prompt

当输入为 JSON 字符串或 bytes 且需要按目标类型校验时，调用 TypeAdapter.validate_json 完成解析与类型验证，返回验证后的类型化对象 T。若输入已是 Python 对象，应改用 validate_python。

## Objective

对 JSON 字符串或字节执行解析与类型验证并返回验证后的对象
## Applicable Signals

- 输入为 JSON 字符串或 bytes 需要校验
- 需要将 JSON 载荷直接转为类型化对象

## Contraindications

- 输入已是 Python 对象，应改用 validate_python

## Intervention Moves

- 确认输入为 JSON 字符串或 bytes
- 调用 TypeAdapter.validate_json 对目标类型执行解析与验证
- 返回验证后的类型化对象 T

## Workflow Steps

- 确认输入为 JSON 字符串或 bytes
- 调用 TypeAdapter.validate_json 对目标类型执行解析与验证
- 返回验证后的类型化对象 T

## Constraints

- 仅用于 JSON 字符串或 bytes 输入
- 输入为 Python 对象时应改用 validate_python

## Cautions

- 使用 TypeAdapter 配合 Pydantic dataclass 时不支持 from_attributes 参数

## Output Contract

- 返回通过验证的类型化对象 T

## Triggers

- 输入为 JSON 字符串或 bytes 需要校验
- 需要将 JSON 载荷直接转为类型化对象
