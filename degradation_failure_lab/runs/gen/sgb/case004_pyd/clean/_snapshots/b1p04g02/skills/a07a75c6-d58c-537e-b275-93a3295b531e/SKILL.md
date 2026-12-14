---
id: "a07a75c6-d58c-537e-b275-93a3295b531e"
name: "TypeAdapter.rebuild 重建 schema"
description: "调用 TypeAdapter.rebuild 尝试重建适配器类型的 pydantic-core schema，可控制 force、raise_errors 及命名空间深度参数；当类型定义或命名空间在构造后发生变化、需要刷新 schema 时使用。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "schema"
  - "rebuild"
  - "命名空间"
triggers:
  - "前向引用或类型定义在构造后更新"
  - "需要强制刷新 pydantic-core schema"
  - "TypeAdapter 校验/序列化行为与当前类型不一致"
---

# TypeAdapter.rebuild 重建 schema

调用 TypeAdapter.rebuild 尝试重建适配器类型的 pydantic-core schema，可控制 force、raise_errors 及命名空间深度参数；当类型定义或命名空间在构造后发生变化、需要刷新 schema 时使用。

## Prompt

当 TypeAdapter 所适配的类型或命名空间在构造后发生变化时，调用 rebuild 重建 pydantic-core schema。按需设置 force 强制重建、raise_errors 控制错误抛出，并可通过 _parent_namespace_depth 与 _types_namespace 提供正确的命名空间。检查返回值以确认重建结果。

## Objective

在类型或命名空间变化后重建适配器 schema
## Applicable Signals

- 前向引用或类型定义在构造后更新
- 需要强制刷新 pydantic-core schema

## Contraindications

- schema 已正确且无变化

## Intervention Moves

- 调用 rebuild 并传入 force、raise_errors 等参数
- 必要时通过 _parent_namespace_depth 或 _types_namespace 提供正确命名空间
- 检查返回的 bool 或 None 结果

## Workflow Steps

- 确认类型或命名空间确实在构造后发生变化
- 调用 rebuild，按需设置 force 与 raise_errors
- 如命名空间解析不正确，调整 _parent_namespace_depth 或传入 _types_namespace
- 检查返回值确认重建结果

## Constraints

- rebuild 为关键字参数调用：force、raise_errors、_parent_namespace_depth、_types_namespace
- 命名空间需与所适配类型匹配

## Cautions

- TypeAdapter 无法确定类型来源模块，命名空间解析可能与 BaseModel 存在细微差异
- 复杂前向引用场景下命名空间可能解析错误

## Output Contract

- 返回重建结果（bool 或 None），schema 与当前类型一致

## Triggers

- 前向引用或类型定义在构造后更新
- 需要强制刷新 pydantic-core schema
- TypeAdapter 校验/序列化行为与当前类型不一致
