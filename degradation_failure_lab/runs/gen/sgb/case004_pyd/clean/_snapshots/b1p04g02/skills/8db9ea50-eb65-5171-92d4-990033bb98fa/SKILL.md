---
id: "8db9ea50-eb65-5171-92d4-990033bb98fa"
name: "validate_strings 字符串数据校验"
description: "使用 TypeAdapter 的 validate_strings 方法，对包含字符串数据的对象按模型进行校验，并返回类型化对象。适用于输入以字符串形式提供、需要转换为类型化对象的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "type_adapter"
  - "validate_strings"
  - "字符串校验"
triggers:
  - "输入对象含字符串数据需按模型校验"
  - "需要将字符串形式的数据转换为类型化对象"
---

# validate_strings 字符串数据校验

使用 TypeAdapter 的 validate_strings 方法，对包含字符串数据的对象按模型进行校验，并返回类型化对象。适用于输入以字符串形式提供、需要转换为类型化对象的场景。

## Prompt

当输入对象包含字符串数据且需要按模型校验时，调用 TypeAdapter 的 validate_strings 方法执行校验，并返回校验后的类型化对象 T。若输入已是类型化对象、无需字符串解析，则不要使用本技能。

## Objective

校验对象中的字符串数据并返回类型化对象
## Applicable Signals

- 输入对象含字符串数据需按模型校验

## Contraindications

- 输入已是类型化对象无需字符串解析

## Intervention Moves

- 调用 TypeAdapter.validate_strings 对含字符串数据的对象执行校验
- 返回校验后的类型化对象 T

## Workflow Steps

- 确认输入对象包含字符串数据且需要按模型校验
- 调用 TypeAdapter 的 validate_strings 方法执行校验
- 返回校验后的类型化对象 T

## Constraints

- 仅用于字符串数据校验场景
- 输入已是类型化对象时不适用

## Cautions

- 校验失败时应按 pydantic 校验错误处理，而非静默返回

## Output Contract

- 返回校验后的类型化对象 T

## Triggers

- 输入对象含字符串数据需按模型校验
- 需要将字符串形式的数据转换为类型化对象
