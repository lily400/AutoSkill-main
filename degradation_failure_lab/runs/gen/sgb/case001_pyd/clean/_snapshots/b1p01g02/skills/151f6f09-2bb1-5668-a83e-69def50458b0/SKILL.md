---
id: "151f6f09-2bb1-5668-a83e-69def50458b0"
name: "Pydantic 校验器顺序与特殊类型参考"
description: "参考性说明：帮助理解并控制多个 Pydantic 校验器的执行顺序，并处理 InstanceOf、SkipValidation 等特殊类型与跳过校验的场景。适用于多校验器协作或需要类型实例校验时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validators"
  - "ordering"
  - "special-types"
  - "InstanceOf"
  - "SkipValidation"
triggers:
  - "存在多个校验器需确定执行顺序"
  - "需要实例类型校验或跳过校验"
examples:
  - input: "字段类型为 list[InstanceOf[Fruit]]，传入 [Banana(), 'Apple']"
    output: "触发 ValidationError，提示 fruits.1 应为 Fruit 实例（type=is_instance_of）"
    notes: "展示 InstanceOf 的实例校验与报错形式"
---

# Pydantic 校验器顺序与特殊类型参考

参考性说明：帮助理解并控制多个 Pydantic 校验器的执行顺序，并处理 InstanceOf、SkipValidation 等特殊类型与跳过校验的场景。适用于多校验器协作或需要类型实例校验时。

## Prompt

当需要确定多个校验器的执行顺序，或需要使用实例类型校验、跳过校验等特殊类型能力时，提供参考说明：说明校验器顺序规则、InstanceOf 的实例校验行为与报错形式、SkipValidation 跳过字段校验的用法。仅作参考性说明，不替代具体校验器实现。

## Objective

掌握校验器顺序规则与特殊类型用法
## Applicable Signals

- 存在多个校验器需确定执行顺序
- 需要实例类型校验或跳过校验

## Contraindications

- 单一校验器且无特殊类型需求

## Intervention Moves

- 说明校验器执行顺序规则
- 说明 InstanceOf 用于校验字段值是否为指定类型的实例
- 说明 SkipValidation 可跳过字段校验

## Workflow Steps

- 确认是否存在多个校验器或特殊类型需求
- 依据顺序规则说明校验器执行先后
- 说明 InstanceOf 的实例校验语义与校验失败时的报错形式
- 说明 SkipValidation 跳过字段校验的用法

## Constraints

- 仅作参考性说明，不替代具体校验器实现
- 不扩展到本参考范围外的校验器主题

## Cautions

- InstanceOf 校验失败会抛出 ValidationError，错误类型为 is_instance_of

## Output Contract

- 明确校验器顺序与特殊类型用法的参考说明

## Example Therapist Responses

### Example 1

- Client/Input: 字段类型为 list[InstanceOf[Fruit]]，传入 [Banana(), 'Apple']
- Therapist/Output: 触发 ValidationError，提示 fruits.1 应为 Fruit 实例（type=is_instance_of）
- Notes: 展示 InstanceOf 的实例校验与报错形式

## Triggers

- 存在多个校验器需确定执行顺序
- 需要实例类型校验或跳过校验

## Examples

### Example 1

Input:

  字段类型为 list[InstanceOf[Fruit]]，传入 [Banana(), 'Apple']

Output:

  触发 ValidationError，提示 fruits.1 应为 Fruit 实例（type=is_instance_of）

Notes:

  展示 InstanceOf 的实例校验与报错形式
