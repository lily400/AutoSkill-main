---
id: "81f7bb46-dc9b-535d-9e3b-0c0748df2b40"
name: "TypeAdapter JSON Schema 生成"
description: "使用 TypeAdapter.json_schema 为适配类型生成 JSON schema，用于对外暴露类型契约或文档化类型结构。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "json_schema"
  - "schema 生成"
triggers:
  - "需要该类型的 JSON schema"
  - "需要对外暴露类型契约"
---

# TypeAdapter JSON Schema 生成

使用 TypeAdapter.json_schema 为适配类型生成 JSON schema，用于对外暴露类型契约或文档化类型结构。

## Prompt

调用 TypeAdapter 的 json_schema 方法，为已适配的类型生成 JSON schema。仅用于产出 schema 元数据，不用于序列化数据实例或运行时校验实例。

## Objective

为适配类型生成 JSON schema
## Applicable Signals

- 需要该类型的 JSON schema
- 需要对外暴露类型契约

## Contraindications

- 需要实际序列化数据实例
- 需要运行时校验实例

## Intervention Moves

- 调用 TypeAdapter.json_schema 生成适配类型的 JSON schema

## Workflow Steps

- 确认目标类型已通过 TypeAdapter 适配
- 调用 json_schema 方法生成该类型的 JSON schema
- 返回生成的 schema 结构

## Constraints

- 仅用于生成 schema 元数据，不用于序列化数据实例
- 不用于运行时校验实例

## Cautions

- json_schema 面向 schema 元数据而非数据序列化，目标不同

## Output Contract

- 返回适配类型的 JSON schema 结构

## Triggers

- 需要该类型的 JSON schema
- 需要对外暴露类型契约
