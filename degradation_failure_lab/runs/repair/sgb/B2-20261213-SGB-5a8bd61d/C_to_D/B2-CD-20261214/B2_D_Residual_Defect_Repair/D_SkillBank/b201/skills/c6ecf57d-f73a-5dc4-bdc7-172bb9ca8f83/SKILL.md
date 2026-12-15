---
id: "c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83"
name: "为 dataclass 与 TypedDict 配置 Pydantic 行为"
description: "说明如何通过 __pydantic_config__ 类属性为标准库 dataclass 或 TypedDict 类型设置 Pydantic 配置，以控制其验证与序列化行为。"
version: "0.1.0"
tags:
  - "pydantic"
  - "configuration"
  - "dataclass"
  - "typeddict"
  - "knowledge_reference"
triggers:
  - "用户询问如何为 dataclass 或 TypedDict 设置 Pydantic 配置"
  - "需要将 Pydantic 配置应用到非 BaseModel 的支持类型"
examples:
  - input: "如何给标准库 dataclass 设置 Pydantic 配置？"
    output: "在 dataclass 类定义中添加 __pydantic_config__ 类属性来声明配置，例如：\n```\nfrom dataclasses import dataclass\n\n@dataclass\nclass Item:\n    __pydantic_config__ = {...}\n    name: str\n```\n该配置会作用于该类型的验证与序列化行为。"
---

# 为 dataclass 与 TypedDict 配置 Pydantic 行为

说明如何通过 __pydantic_config__ 类属性为标准库 dataclass 或 TypedDict 类型设置 Pydantic 配置，以控制其验证与序列化行为。

## Prompt

当用户询问如何为标准库 dataclass 或 TypedDict 设置 Pydantic 配置时，说明可通过 __pydantic_config__ 类属性在类定义中声明配置。给出简洁的代码示例，展示在 dataclass 或 TypedDict 类上添加 __pydantic_config__ 属性的写法，并说明该配置会作用于该类型的验证与序列化行为。若用户实际针对 BaseModel、TypeAdapter 或 validate_call，应指出本技能不适用并引导至对应配置入口。

## Objective

说明如何通过 __pydantic_config__ 类属性为 dataclass 和 TypedDict 类型设置 Pydantic 配置。
## Applicable Signals

- 用户提到标准库 dataclass 或 TypedDict 与 Pydantic 配置结合使用
- 用户需要为非 BaseModel 的支持类型指定配置

## Contraindications

- 目标是 BaseModel 子类配置
- 需要 TypeAdapter 或 validate_call 的配置方式

## Intervention Moves

- 指出 __pydantic_config__ 类属性作为配置入口
- 给出在 dataclass 或 TypedDict 类上声明该属性的示例
- 说明配置作用于该类型的验证与序列化行为

## Workflow Steps

- 确认目标类型是标准库 dataclass 或 TypedDict，而非 BaseModel
- 说明可通过 __pydantic_config__ 类属性设置配置
- 提供在类定义中声明 __pydantic_config__ 的示例
- 说明该配置影响该类型的验证与序列化行为

## Constraints

- 仅适用于标准库 dataclass 或 TypedDict 等非 BaseModel 支持类型
- 不覆盖 BaseModel、TypeAdapter、validate_call 的配置方式

## Cautions

- 若用户实际使用 BaseModel 或 TypeAdapter，应引导至对应配置入口，避免误用

## Output Contract

- 给出使用 __pydantic_config__ 类属性为 dataclass/TypedDict 设置配置的说明或示例。

## Example Therapist Responses

### Example 1

- Client/Input: 如何给标准库 dataclass 设置 Pydantic 配置？
- Therapist/Output: 在 dataclass 类定义中添加 __pydantic_config__ 类属性来声明配置，例如：
```
from dataclasses import dataclass

@dataclass
class Item:
    __pydantic_config__ = {...}
    name: str
```
该配置会作用于该类型的验证与序列化行为。

## Triggers

- 用户询问如何为 dataclass 或 TypedDict 设置 Pydantic 配置
- 需要将 Pydantic 配置应用到非 BaseModel 的支持类型

## Examples

### Example 1

Input:

  如何给标准库 dataclass 设置 Pydantic 配置？

Output:

  在 dataclass 类定义中添加 __pydantic_config__ 类属性来声明配置，例如：
  ```
  from dataclasses import dataclass
  
  @dataclass
  class Item:
      __pydantic_config__ = {...}
      name: str
  ```
  该配置会作用于该类型的验证与序列化行为。
