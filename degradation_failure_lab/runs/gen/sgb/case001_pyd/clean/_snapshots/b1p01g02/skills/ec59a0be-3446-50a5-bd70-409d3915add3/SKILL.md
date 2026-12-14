---
id: "ec59a0be-3446-50a5-bd70-409d3915add3"
name: "before 验证器安全实现"
description: "在 Pydantic 模型实例化前，用 before 验证器校验或转换原始输入；当校验失败时，避免直接修改输入值，以防变更值经 union 传递给其他验证器。适用于需要预处理任意原始输入的模型级校验。"
version: "0.1.0"
tags:
  - "pydantic"
  - "before-validator"
  - "model-validation"
  - "raw-input"
triggers:
  - "需要在模型实例化前校验或转换原始输入"
  - "输入可能为任意对象，无法依赖已解析字段"
  - "使用 before 模式实现模型级校验"
examples:
  - input: "需要在模型实例化前校验原始输入，且后续可能抛出校验错误"
    output: "实现 before 验证器，基于副本处理原始输入并返回结果，不直接修改原值"
    notes: "避免变更值经 union 传递给其他验证器"
---

# before 验证器安全实现

在 Pydantic 模型实例化前，用 before 验证器校验或转换原始输入；当校验失败时，避免直接修改输入值，以防变更值经 union 传递给其他验证器。适用于需要预处理任意原始输入的模型级校验。

## Prompt

实现 before 验证器时，先确认校验对象是模型实例化前的原始输入，而不是已解析的模型字段。在验证器内处理原始输入；若后续可能抛出校验错误，不要直接修改原值，应基于副本或新对象返回结果，避免变更值经 union 传递给其他验证器。

## Objective

安全实现实例化前的原始输入校验
## Applicable Signals

- 校验逻辑必须在模型实例化前运行
- 输入可能是任意对象，需要先做类型或结构预处理
- 使用 union 且担心变更值影响其他验证器

## Contraindications

- 校验依赖已解析的模型字段
- 无需处理原始输入
- 校验逻辑更适合放在 after 验证器中

## Intervention Moves

- 确认校验对象为原始输入而非已解析字段
- 在 before 验证器中完成必要的校验或转换
- 若后续可能抛出校验错误，避免直接修改原值，改为返回副本或新对象

## Workflow Steps

- 判断校验是否必须在实例化前对原始输入执行
- 编写 before 验证器，接收并检查原始输入
- 如需转换，基于副本或新对象生成结果，不直接修改原值
- 在校验失败时抛出明确的校验错误

## Constraints

- before 验证器运行于模型实例化之前，只能依赖原始输入
- 避免在校验失败前直接修改输入值

## Cautions

- 使用 union 时，被修改的值可能传递给其他验证器，导致非预期结果

## Output Contract

- 返回一个不直接变更输入值的 before 验证器方法，能在实例化前安全校验或转换原始输入。

## Example Therapist Responses

### Example 1

- Client/Input: 需要在模型实例化前校验原始输入，且后续可能抛出校验错误
- Therapist/Output: 实现 before 验证器，基于副本处理原始输入并返回结果，不直接修改原值
- Notes: 避免变更值经 union 传递给其他验证器

## Triggers

- 需要在模型实例化前校验或转换原始输入
- 输入可能为任意对象，无法依赖已解析字段
- 使用 before 模式实现模型级校验

## Examples

### Example 1

Input:

  需要在模型实例化前校验原始输入，且后续可能抛出校验错误

Output:

  实现 before 验证器，基于副本处理原始输入并返回结果，不直接修改原值

Notes:

  避免变更值经 union 传递给其他验证器
