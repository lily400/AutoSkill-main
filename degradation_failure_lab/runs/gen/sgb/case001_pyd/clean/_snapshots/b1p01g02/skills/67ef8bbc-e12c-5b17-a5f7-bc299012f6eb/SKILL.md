---
id: "67ef8bbc-e12c-5b17-a5f7-bc299012f6eb"
name: "字段校验器返回值契约"
description: "在编写 Pydantic 字段校验器时，确保校验通过后返回（可能已转换的）值，而不是返回 None 或丢弃结果；用于实现自定义字段级校验逻辑。"
version: "0.1.0"
tags:
  - "pydantic"
  - "field_validator"
  - "返回值契约"
  - "字段校验"
triggers:
  - "需要为单个字段添加自定义校验逻辑"
  - "使用 field_validator 装饰器编写校验函数"
examples:
  - input: "使用 field_validator 编写校验函数，检查数值是否为偶数"
    output: "校验通过时 return 该值；校验失败时 raise ValueError(\"1 is not an even number\")"
    notes: "校验失败会以 value_error 类型出现在 ValidationError 中"
---

# 字段校验器返回值契约

在编写 Pydantic 字段校验器时，确保校验通过后返回（可能已转换的）值，而不是返回 None 或丢弃结果；用于实现自定义字段级校验逻辑。

## Prompt

编写字段校验器时，先执行校验或转换逻辑，校验通过后显式 return 校验后的值（可原样返回或返回转换后的值）；校验失败时抛出 ValueError。不要省略 return，也不要返回 None。

## Objective

保证字段校验器正确返回校验后的值，避免校验结果丢失
## Applicable Signals

- 编写 field_validator 装饰的校验函数
- 校验逻辑需要返回原值或转换后的值

## Contraindications

- 需要跨字段或模型级校验时（应使用模型校验器）

## Intervention Moves

- 在校验通过分支显式 return 校验后的值
- 校验失败时抛出 ValueError 以触发 ValidationError

## Workflow Steps

- 实现字段校验逻辑（检查或转换）
- 校验通过时 return 校验后的值（原值或转换值）
- 校验失败时抛出 ValueError

## Constraints

- 校验器必须返回校验后的值，不能返回 None 或省略 return

## Cautions

- 返回未校验的原始值或丢弃转换结果会导致校验结果丢失

## Output Contract

- 校验器函数在校验通过时返回有效值，校验失败时抛出 ValueError

## Example Therapist Responses

### Example 1

- Client/Input: 使用 field_validator 编写校验函数，检查数值是否为偶数
- Therapist/Output: 校验通过时 return 该值；校验失败时 raise ValueError("1 is not an even number")
- Notes: 校验失败会以 value_error 类型出现在 ValidationError 中

## Triggers

- 需要为单个字段添加自定义校验逻辑
- 使用 field_validator 装饰器编写校验函数

## Examples

### Example 1

Input:

  使用 field_validator 编写校验函数，检查数值是否为偶数

Output:

  校验通过时 return 该值；校验失败时 raise ValueError("1 is not an even number")

Notes:

  校验失败会以 value_error 类型出现在 ValidationError 中
