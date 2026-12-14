---
id: "dbd191ee-3409-50eb-aca2-2f881105d19f"
name: "自定义判别器错误信息"
description: "通过向 Discriminator 构造器传入自定义错误类型、消息与上下文，并配合 callable 判别函数，使联合校验错误更简洁可读。适用于普通联合校验错误过于冗长、或需要按输入类型自定义判别逻辑与错误提示的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "error-handling"
  - "validation"
triggers:
  - "普通联合的校验错误过于冗长"
  - "需要按输入类型自定义判别逻辑与错误提示"
  - "希望简化嵌套联合的报错路径"
examples:
  - input: "普通联合 Union[str, 'Model'] 校验嵌套数据时报错冗长"
    output: "使用 callable 判别函数配合 Discriminator 自定义错误，报错简化为 Invalid union member 或 Field required 并指向正确路径"
    notes: "判别函数按 str 与 dict/BaseModel 返回不同成员标签"
---

# 自定义判别器错误信息

通过向 Discriminator 构造器传入自定义错误类型、消息与上下文，并配合 callable 判别函数，使联合校验错误更简洁可读。适用于普通联合校验错误过于冗长、或需要按输入类型自定义判别逻辑与错误提示的场景。

## Prompt

当普通联合（Union）的校验错误过于冗长、或需要按输入类型区分联合成员并定制错误提示时，使用本技能：
1. 定义一个 callable 判别函数，根据输入值的类型（如 str、dict、BaseModel）返回对应的成员标签。
2. 使用 Annotated 将该判别函数与 Union 组合，通过 Discriminator 构造器传入自定义错误类型、消息与上下文参数。
3. 用 model_validate 或 TypeAdapter 触发校验，确认错误信息简洁且指向正确的成员路径。
仅在默认联合错误已足够清晰或无需按输入类型区分成员时避免使用。

## Objective

定制判别联合的错误类型、消息与上下文以简化报错
## Applicable Signals

- 普通联合的校验错误过于冗长
- 需要按输入类型自定义判别逻辑与错误提示

## Contraindications

- 默认联合错误信息已足够清晰
- 无需按输入类型区分联合成员

## Intervention Moves

- 编写 callable 判别函数，按输入类型返回成员标签
- 用 Annotated 将判别函数与 Union 组合
- 通过 Discriminator 构造器传入自定义错误类型、消息与上下文
- 用 model_validate 或 TypeAdapter 触发校验并检查错误输出

## Workflow Steps

- 识别普通联合错误冗长的具体场景
- 定义 callable 判别函数，按输入类型返回成员标签
- 用 Annotated 组合判别函数与 Union，并通过 Discriminator 传入自定义错误类型、消息与上下文
- 用 model_validate 或 TypeAdapter 触发校验，确认错误信息简洁且路径正确

## Constraints

- 判别函数需覆盖所有预期输入类型
- 自定义错误配置需通过 Discriminator 构造器参数传入

## Cautions

- 判别函数未覆盖的输入类型可能导致意外错误
- 自定义错误消息应保持与成员语义一致

## Output Contract

- 带自定义错误类型与消息的 Discriminator 配置，且校验错误输出简洁可读

## Example Therapist Responses

### Example 1

- Client/Input: 普通联合 Union[str, 'Model'] 校验嵌套数据时报错冗长
- Therapist/Output: 使用 callable 判别函数配合 Discriminator 自定义错误，报错简化为 Invalid union member 或 Field required 并指向正确路径
- Notes: 判别函数按 str 与 dict/BaseModel 返回不同成员标签

## Triggers

- 普通联合的校验错误过于冗长
- 需要按输入类型自定义判别逻辑与错误提示
- 希望简化嵌套联合的报错路径

## Examples

### Example 1

Input:

  普通联合 Union[str, 'Model'] 校验嵌套数据时报错冗长

Output:

  使用 callable 判别函数配合 Discriminator 自定义错误，报错简化为 Invalid union member 或 Field required 并指向正确路径

Notes:

  判别函数按 str 与 dict/BaseModel 返回不同成员标签
