---
id: "4c417d94-5cb6-5b12-b0fe-955c4c161c86"
name: "多类型适配器合并生成 JSON Schema"
description: "使用 TypeAdapter.json_schemas 静态方法，将多个类型适配器的定义合并生成一个包含共享 definitions 的 JSON Schema 字典，适用于需要为多个独立类型统一导出 schema 的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "type_adapter"
  - "json_schema"
  - "schema_export"
triggers:
  - "需要为多个类型同时导出 JSON Schema"
  - "希望合并多个适配器的 definitions 避免重复"
---

# 多类型适配器合并生成 JSON Schema

使用 TypeAdapter.json_schemas 静态方法，将多个类型适配器的定义合并生成一个包含共享 definitions 的 JSON Schema 字典，适用于需要为多个独立类型统一导出 schema 的场景。

## Prompt

当需要为多个类型适配器统一导出 JSON Schema 时，调用 TypeAdapter.json_schemas 静态方法，传入多个类型适配器，生成一个包含合并 definitions 的 JSON Schema 字典并返回。仅用于 schema 导出，不用于运行时验证。

## Objective

为多个类型适配器生成合并的 JSON Schema 字典
## Applicable Signals

- 需要为多个类型同时导出 JSON Schema
- 希望合并多个适配器的 definitions 避免重复

## Contraindications

- 只需单个模型的 schema 时
- 需要运行时验证而非 schema 导出时

## Intervention Moves

- 调用 TypeAdapter.json_schemas 静态方法
- 传入多个类型适配器
- 获取包含合并 definitions 的 JSON Schema 字典

## Workflow Steps

- 确认需要为多个类型适配器统一导出 schema
- 调用 TypeAdapter.json_schemas 静态方法并传入多个类型适配器
- 接收返回的包含合并 definitions 的 JSON Schema 字典

## Constraints

- 仅用于 schema 导出，不用于运行时验证
- 仅在需要多个类型合并导出时使用

## Cautions

- 单个模型 schema 场景应使用单模型 schema 生成方式，而非本方法

## Output Contract

- 返回包含合并 definitions 的 dict[str, Any] JSON Schema

## Triggers

- 需要为多个类型同时导出 JSON Schema
- 希望合并多个适配器的 definitions 避免重复
