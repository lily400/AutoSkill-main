---
id: "d9978029-2f6e-52e7-8d05-b416aacadfcf"
name: "dump_python 序列化为 Python 对象"
description: "使用 TypeAdapter.dump_python 将适配类型的实例导出为 Python 对象，适用于需要把类型化实例转为可传递的 Python 数据结构时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "type_adapter"
  - "dump_python"
  - "序列化"
triggers:
  - "需要将类型化实例转为 Python 对象"
  - "需要把适配类型实例导出为可传递的 Python 数据结构"
---

# dump_python 序列化为 Python 对象

使用 TypeAdapter.dump_python 将适配类型的实例导出为 Python 对象，适用于需要把类型化实例转为可传递的 Python 数据结构时。

## Prompt

当调用方需要把 TypeAdapter 适配类型的实例转换为 Python 对象（而非 JSON 字符串）时，调用 TypeAdapter.dump_python 执行序列化，并返回序列化后的 Python 对象。仅执行这一单一序列化动作，不承担验证或默认值获取职责。

## Objective

将适配类型实例序列化为 Python 对象
## Applicable Signals

- 调用方持有 TypeAdapter 适配类型的实例并需要 Python 对象输出

## Contraindications

- 需要 JSON 字符串输出而非 Python 对象
- 需要执行验证或获取默认值

## Intervention Moves

- 调用 TypeAdapter.dump_python 对实例进行序列化
- 返回序列化得到的 Python 对象

## Workflow Steps

- 确认目标为将适配类型实例转为 Python 对象
- 调用 TypeAdapter.dump_python 执行序列化
- 返回序列化后的 Python 对象

## Constraints

- 仅执行序列化动作，不混入验证或默认值获取

## Cautions

- 若调用方需要 JSON 字符串，应改用其他序列化方式而非本技能

## Output Contract

- 返回序列化后的 Python 对象（Any）

## Triggers

- 需要将类型化实例转为 Python 对象
- 需要把适配类型实例导出为可传递的 Python 数据结构
