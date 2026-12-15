---
id: "42542ef2-af84-515d-be30-b03db7b89b2a"
name: "TypeAdapter 配置与验证/序列化"
description: "使用 TypeAdapter 对受支持的类型执行验证或序列化，并在直接包装类型无自身配置能力时通过 config 配置适配器。"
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

对受支持的类型使用 TypeAdapter。传递适配器配置前先核对被包装类型的自身配置能力。

## Prompt

通过 TypeAdapter 构造参数 config 接受 ConfigDict。直接包装本身支持配置的类型时，传入 config 会触发 usage error。配置传播仍遵循各类型的配置边界。例如 TypeAdapter(list[str], config=ConfigDict(coerce_numbers_to_str=True)) 的 validate_python([1, 2]) 得到 ['1', '2']。

## Objective

为任意受支持类型配置并执行验证/序列化
## Applicable Signals

- 目标是受支持且需要独立适配的类型
- 希望配置独立于模型类定义

## Contraindications

- 直接包装自身支持配置的类型时，不向适配器传 config。

## Intervention Moves

- 确认目标类型属于受支持类型
- 构造 TypeAdapter 实例承载该类型
- 拟传 config 时先核对包装类型的配置能力，再构造适配器。
- 通过实例执行验证或序列化并检查结果

## Workflow Steps

- 确认目标属于受支持类型，并检查其自身配置能力。
- 构造 TypeAdapter 实例并绑定目标类型
- 没有自身配置能力时可传 config；已有配置能力时传 config 会触发 usage error。
- 调用实例执行验证或序列化
- 检查输出是否符合预期

## Constraints

- 仅对受支持类型使用 TypeAdapter
- TypeAdapter 的 config 不覆盖直接包装类型自己的配置，配置传播仍按原规则处理。

## Cautions

- 类型可以自行配置时使用该类型的入口；限制针对额外传入适配器 config。

## Output Contract

- 输出验证或序列化结果。若直接包装自身支持配置的类型且传入 config，报告 usage error。

## Triggers

- 需对非 BaseModel 类型做验证或序列化
- 需要独立于模型类的类型适配
