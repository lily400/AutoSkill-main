---
id: "09f26f38-49ec-5289-8ff0-6c33db904d0a"
name: "TypeAdapter 联合独立校验"
description: "当待校验对象是联合类型本身而非完整 BaseModel 时，使用 TypeAdapter 构造器执行 validate_python，返回判别后的具体成员实例。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "type_adapter"
  - "validation"
triggers:
  - "待校验对象是联合类型而非 BaseModel"
  - "需要直接获得判别后的具体成员实例"
examples:
  - input: "type_adapter = TypeAdapter(Pet); type_adapter.validate_python({'pet_type': 'cat', 'color': 'black', 'black_name': 'felix'})"
    output: "BlackCat(pet_type='cat', color='black', black_name='felix')"
---

# TypeAdapter 联合独立校验

当待校验对象是联合类型本身而非完整 BaseModel 时，使用 TypeAdapter 构造器执行 validate_python，返回判别后的具体成员实例。

## Prompt

确认待校验目标是联合类型（而非承载该字段的 BaseModel）。用 TypeAdapter(联合类型) 构造适配器，调用 validate_python 传入数据，返回判别后的具体成员模型实例。若已有完整 BaseModel 承载该字段，或需要模型级配置/序列化行为，则改用模型校验而非本技能。

## Objective

对纯联合类型执行独立校验并得到具体成员对象
## Applicable Signals

- 待校验对象是联合类型而非 BaseModel
- 需要直接获得判别后的具体成员实例

## Contraindications

- 已有完整 BaseModel 承载该字段
- 需要模型级配置或序列化行为

## Intervention Moves

- 用 TypeAdapter 包装联合类型构造适配器
- 调用 validate_python 传入待校验数据
- 返回判别后的具体成员模型实例

## Workflow Steps

- 确认待校验目标是联合类型而非 BaseModel
- 构造 TypeAdapter(联合类型)
- 调用 type_adapter.validate_python(数据)
- 返回具体成员模型实例

## Constraints

- 仅用于联合类型本身的独立校验
- 不替代 BaseModel 的模型级配置与序列化

## Cautions

- 校验失败时抛出 ValidationError，需由调用方处理

## Output Contract

- 校验通过后返回的具体成员模型实例

## Example Therapist Responses

### Example 1

- Client/Input: type_adapter = TypeAdapter(Pet); type_adapter.validate_python({'pet_type': 'cat', 'color': 'black', 'black_name': 'felix'})
- Therapist/Output: BlackCat(pet_type='cat', color='black', black_name='felix')

## Triggers

- 待校验对象是联合类型而非 BaseModel
- 需要直接获得判别后的具体成员实例

## Examples

### Example 1

Input:

  type_adapter = TypeAdapter(Pet); type_adapter.validate_python({'pet_type': 'cat', 'color': 'black', 'black_name': 'felix'})

Output:

  BlackCat(pet_type='cat', color='black', black_name='felix')
