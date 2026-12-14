---
id: "045e038b-4a1a-5f9c-8e74-84528e6dcb38"
name: "Pydantic 校验器异常抛出规范"
description: "在字段或模型校验器内部，通过抛出 ValueError、AssertionError 或 PydanticCustomError 来触发校验失败，并依据场景选择合适异常类型。适用于需要在校验器中拒绝非法值或自定义错误信息时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validator"
  - "exception"
  - "validation_error"
triggers:
  - "需要在字段或模型校验器中拒绝非法值"
  - "需要自定义错误信息或错误类型"
  - "在校验器内选择异常抛出方式"
examples:
  - input: "字段校验器中检测到非法值，需要拒绝"
    output: "raise ValueError('invalid value')"
    notes: "ValueError 是最常见的校验器异常类型"
  - input: "需要自定义错误类型与信息"
    output: "from pydantic_core import PydanticCustomError; raise PydanticCustomError(...)"
    notes: "更灵活但写法更冗长"
---

# Pydantic 校验器异常抛出规范

在字段或模型校验器内部，通过抛出 ValueError、AssertionError 或 PydanticCustomError 来触发校验失败，并依据场景选择合适异常类型。适用于需要在校验器中拒绝非法值或自定义错误信息时。

## Prompt

当在 Pydantic 字段校验器或模型校验器中需要拒绝非法输入时，按以下方式抛出校验错误：
1. 默认优先使用 ValueError，这是校验器中最常见的异常类型。
2. 若使用 assert 语句，需注意在 Python 以 -O 优化标志运行时 assert 会被跳过，因此不要依赖 assert 作为唯一校验手段。
3. 当需要更灵活的错误类型或自定义错误信息时，使用 pydantic_core 的 PydanticCustomError（写法更冗长但更灵活）。
4. 确保异常在校验器内部抛出，使 Pydantic 将其转换为对应的校验错误。
仅在校验器上下文中使用本规范，不要在非校验器代码中用它处理业务异常。

## Objective

在校验器内部正确抛出校验错误以拒绝非法输入
## Applicable Signals

- 校验器需要拒绝非法值
- 需要自定义错误信息或错误类型

## Contraindications

- 仅需使用内置字段约束即可完成校验
- 在非校验器代码中处理业务异常

## Intervention Moves

- 优先抛出 ValueError
- 使用 assert 时注意 -O 优化标志会跳过断言
- 需要灵活性时使用 PydanticCustomError

## Workflow Steps

- 判断是否需要在校验器中拒绝该输入
- 默认选择 ValueError 抛出
- 若使用 assert，确认运行环境未启用 -O 优化标志
- 若需自定义错误类型或信息，改用 PydanticCustomError
- 在校验器内部抛出异常以生成对应校验错误

## Constraints

- 异常必须在校验器内部抛出
- 不要将 assert 作为唯一校验手段

## Cautions

- assert 语句在 Python 以 -O 优化标志运行时会被跳过
- PydanticCustomError 写法比 ValueError 更冗长

## Output Contract

- 校验器在非法输入时抛出受支持的异常类型（ValueError、AssertionError 或 PydanticCustomError）并产生对应校验错误

## Example Therapist Responses

### Example 1

- Client/Input: 字段校验器中检测到非法值，需要拒绝
- Therapist/Output: raise ValueError('invalid value')
- Notes: ValueError 是最常见的校验器异常类型

### Example 2

- Client/Input: 需要自定义错误类型与信息
- Therapist/Output: from pydantic_core import PydanticCustomError; raise PydanticCustomError(...)
- Notes: 更灵活但写法更冗长

## Triggers

- 需要在字段或模型校验器中拒绝非法值
- 需要自定义错误信息或错误类型
- 在校验器内选择异常抛出方式

## Examples

### Example 1

Input:

  字段校验器中检测到非法值，需要拒绝

Output:

  raise ValueError('invalid value')

Notes:

  ValueError 是最常见的校验器异常类型

### Example 2

Input:

  需要自定义错误类型与信息

Output:

  from pydantic_core import PydanticCustomError; raise PydanticCustomError(...)

Notes:

  更灵活但写法更冗长
