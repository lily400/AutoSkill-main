---
id: "a41bca5e-cf04-5fe5-a691-b50b99a60a66"
name: "TypeAdapter JSON 序列化"
description: "使用 TypeAdapter 将适配类型的实例序列化为 JSON 字节。当需要把任意（非 BaseModel）类型实例转成 JSON 表示时调用。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "dump_json"
  - "序列化"
triggers:
  - "需要把非 BaseModel 类型实例转成 JSON"
  - "需要 bytes 形式的 JSON 表示"
---

# TypeAdapter JSON 序列化

使用 TypeAdapter 将适配类型的实例序列化为 JSON 字节。当需要把任意（非 BaseModel）类型实例转成 JSON 表示时调用。

## Prompt

确认目标类型已通过 TypeAdapter 适配，且调用方需要 JSON 字节而非 Python 对象。调用 TypeAdapter 的 dump_json 方法，传入待序列化的实例，返回其 JSON 表示的 bytes。若调用方需要 Python 对象或目标类型未适配，则不要使用本技能。

## Objective

将适配类型的实例序列化为 JSON bytes
## Applicable Signals

- 需要把非 BaseModel 类型实例转成 JSON
- 需要 bytes 形式的 JSON 表示

## Contraindications

- 需要 Python 对象而非 JSON 字节
- 目标类型未通过 TypeAdapter 适配

## Intervention Moves

- 确认目标类型已通过 TypeAdapter 适配
- 调用 dump_json 并传入实例
- 返回 JSON 表示的 bytes

## Workflow Steps

- 确认目标类型已通过 TypeAdapter 适配
- 调用 TypeAdapter.dump_json 传入待序列化实例
- 返回该实例 JSON 表示的 bytes

## Constraints

- 仅适用于已通过 TypeAdapter 适配的类型
- 输出为 bytes 形式的 JSON 表示

## Cautions

- 若调用方需要 Python 对象而非 JSON 字节，应改用其他序列化方式

## Output Contract

- 返回该实例 JSON 表示的 bytes

## Triggers

- 需要把非 BaseModel 类型实例转成 JSON
- 需要 bytes 形式的 JSON 表示
