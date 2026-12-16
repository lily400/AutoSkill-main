---
id: "42542ef2-af84-515d-be30-b03db7b89b2a"
name: "TypeAdapter 配置与验证/序列化"
description: "通过 TypeAdapter 为不直接支持自身配置的受支持类型应用配置，以控制验证与序列化行为；若直接包装已支持配置的类型并传参 config 将引发 usage error。适用于非 BaseModel 类型的独立验证或序列化场景。"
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

通过 TypeAdapter 为不直接支持自身配置的受支持类型应用配置，以控制验证与序列化行为；若直接包装已支持配置的类型并传参 config 将引发 usage error。适用于非 BaseModel 类型的独立验证或序列化场景。

## Prompt

当需要对非 BaseModel 的受支持类型进行验证或序列化时，使用 TypeAdapter 承载该类型并应用配置。先确认目标类型不是已有模型类可直接承载配置的情形，再构造 TypeAdapter 实例，按需传入配置，最后通过该实例执行验证或序列化并检查结果。强制限制：若 TypeAdapter 直接包装本身支持配置的类型（如 BaseModel、Pydantic dataclass 或带配置的 dataclass/TypedDict）时同时传入 config 参数，会抛出 usage error；此外，TypeAdapter 上的配置传播遵循与模型相同的传播规则。

## Objective

为任意受支持类型配置并执行验证/序列化
## Applicable Signals

- 目标类型不是 BaseModel，但需要验证或序列化
- 希望配置独立于模型类定义

## Contraindications

- 已有模型类可直接承载配置时，应优先在模型上配置
- TypeAdapter 直接包装本身支持配置的类型并传参 config=...（会触发 usage error）

## Intervention Moves

- 确认目标类型属于受支持类型
- 构造 TypeAdapter 实例承载该类型
- 在实例上应用所需配置
- 通过实例执行验证或序列化并检查结果

## Workflow Steps

- 确认目标类型不是 BaseModel 且属于受支持类型
- 确认目标类型不直接支持自身配置，再构造 TypeAdapter 实例并绑定目标类型
- 按需传入 config=ConfigDict(...) 以控制验证与序列化行为（配置传播规则同样适用）
- 调用实例执行验证或序列化
- 检查输出是否符合预期

## Constraints

- 仅对受支持类型使用 TypeAdapter
- 若 TypeAdapter 直接包装本身支持配置的类型，禁止向 TypeAdapter 传入 config（将抛出 usage error）
- TypeAdapter 的配置传播与模型配置传播规则一致

## Cautions

- 若已有模型类可直接承载配置，改用模型配置以避免重复抽象
- 对已自带/直接支持配置的类型传入 TypeAdapter(..., config=...) 会导致 usage error

## Output Contract

- 配置完成的 TypeAdapter 实例，可用于对目标类型执行验证与序列化。

## Triggers

- 需对非 BaseModel 类型做验证或序列化
- 需要独立于模型类的类型适配
