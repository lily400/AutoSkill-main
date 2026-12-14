---
id: "63e69794-d23c-571a-ac71-9eccb03ca1cc"
name: "捕获并展示 Pydantic 校验错误"
description: "在调用 Pydantic 模型校验时用 try/except 捕获 ValidationError 并打印结构化错误信息，用于调试或向调用方反馈校验失败的具体字段与原因。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validation"
  - "error-handling"
  - "debugging"
triggers:
  - "模型实例化可能抛出 ValidationError"
  - "需要展示校验失败的具体字段与原因"
examples:
  - input: "try:\n    Model(number=1)\nexcept ValidationError as err:\n    print(err)"
    output: "1 validation error for Model\nnumber\n  Value error, 1 is not an even number [type=value_error, input_value=1, input_type=int]"
    notes: "输出包含字段名 number、错误类型 value_error 与输入值 1"
---

# 捕获并展示 Pydantic 校验错误

在调用 Pydantic 模型校验时用 try/except 捕获 ValidationError 并打印结构化错误信息，用于调试或向调用方反馈校验失败的具体字段与原因。

## Prompt

当模型实例化或校验可能抛出 ValidationError 时，用 try/except 包裹调用；在 except 分支中捕获 ValidationError 并打印错误对象，使输出包含字段名、错误类型与输入值等结构化信息。

## Objective

捕获并呈现 Pydantic 校验错误的结构化信息
## Applicable Signals

- 模型实例化可能抛出 ValidationError
- 需要向用户或日志反馈校验失败原因

## Contraindications

- 校验必然成功或错误无需呈现时

## Intervention Moves

- 用 try 包裹模型实例化调用
- 在 except ValidationError as err 分支中捕获错误
- 打印错误对象以输出结构化错误信息

## Workflow Steps

- 用 try 块包裹模型实例化或校验调用
- 在 except ValidationError as err 中捕获异常
- 打印 err，输出包含字段名、错误类型与输入值的结构化信息

## Constraints

- 仅捕获 ValidationError，避免吞掉其他异常
- 错误信息需保留字段名、错误类型与输入值等结构化内容

## Cautions

- 打印内容可能包含输入值，注意避免泄露敏感数据

## Output Contract

- 打印出包含字段名、错误类型与输入值的结构化错误信息

## Example Therapist Responses

### Example 1

- Client/Input: try:
    Model(number=1)
except ValidationError as err:
    print(err)
- Therapist/Output: 1 validation error for Model
number
  Value error, 1 is not an even number [type=value_error, input_value=1, input_type=int]
- Notes: 输出包含字段名 number、错误类型 value_error 与输入值 1

## Triggers

- 模型实例化可能抛出 ValidationError
- 需要展示校验失败的具体字段与原因

## Examples

### Example 1

Input:

  try:
      Model(number=1)
  except ValidationError as err:
      print(err)

Output:

  1 validation error for Model
  number
    Value error, 1 is not an even number [type=value_error, input_value=1, input_type=int]

Notes:

  输出包含字段名 number、错误类型 value_error 与输入值 1
