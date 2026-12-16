---
id: "42542ef2-af84-515d-be30-b03db7b89b2a"
name: "TypeAdapter 配置与验证/序列化"
description: "通过 TypeAdapter 为任意受支持类型应用配置，以控制验证与序列化行为；适用于非 BaseModel 类型的独立验证或序列化场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "配置"
  - "验证"
  - "序列化"
triggers:
  - "需对非 BaseModel 类型做验证或序列化"
  - "需要独立于模型类的类型适配"
---

# TypeAdapter 配置与验证/序列化

通过 TypeAdapter 为任意受支持类型应用配置，以控制验证与序列化行为；适用于非 BaseModel 类型的独立验证或序列化场景。

## Prompt

当需要对非 BaseModel 的受支持类型进行验证或序列化时，使用 TypeAdapter 承载该类型并应用配置。先确认目标类型不是已有模型类可直接承载配置的情形，再构造 TypeAdapter 实例，按需传入配置，最后通过该实例执行验证或序列化并检查结果。

## Objective

为任意受支持类型配置并执行验证/序列化
## Applicable Signals

- 目标类型不是 BaseModel，但需要验证或序列化
- 希望配置独立于模型类定义

## Contraindications

- 已有模型类可直接承载配置时，应优先在模型上配置

## Intervention Moves

- 确认目标类型属于受支持类型
- 构造 TypeAdapter 实例承载该类型
- 在实例上应用所需配置
- 通过实例执行验证或序列化并检查结果

## Workflow Steps

- 确认目标类型不是 BaseModel 且属于受支持类型
- 构造 TypeAdapter 实例并绑定目标类型
- 按需应用配置以控制验证与序列化行为
- 调用实例执行验证或序列化
- 检查输出是否符合预期

## Constraints

- 仅对受支持类型使用 TypeAdapter
- 配置应作用于 TypeAdapter 实例而非模型类

## Cautions

- 若已有模型类可直接承载配置，改用模型配置以避免重复抽象

## Output Contract

- 配置完成的 TypeAdapter 实例，可用于对目标类型执行验证与序列化。

## Triggers

- 需对非 BaseModel 类型做验证或序列化
- 需要独立于模型类的类型适配
