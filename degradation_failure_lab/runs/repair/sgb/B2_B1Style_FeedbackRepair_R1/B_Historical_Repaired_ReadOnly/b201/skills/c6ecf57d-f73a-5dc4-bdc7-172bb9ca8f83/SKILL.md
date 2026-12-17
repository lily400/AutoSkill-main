---
id: "c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83"
name: "为 dataclass 与 TypedDict 配置 Pydantic 行为"
description: "说明如何通过 __pydantic_config__ 类属性或 @with_config(ConfigDict(...)) 装饰器为标准库 dataclass 或 TypedDict 类型设置 Pydantic 配置，以控制其验证与序列化行为（@with_config 可避免在 TypedDict 中直接添加属性引发静态类型检查报错）。"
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
  - input: "如何在不触发静态类型检查器报错的情况下为 TypedDict 设置配置？"
    output: "使用 @with_config(ConfigDict(...)) 装饰器修饰 TypedDict（或在标准库 dataclass 上同样使用）：\n```\nfrom typing_extensions import TypedDict\nfrom pydantic import ConfigDict, with_config\n\n@with_config(ConfigDict(str_to_lower=True))\nclass Item(TypedDict):\n    name: str\n```\n效果与 __pydantic_config__ 相同，且更符合静态类型检查。"
    notes: "避免静态类型检查器对 TypedDict 添加 __pydantic_config__ 报错"
---

# 为 dataclass 与 TypedDict 配置 Pydantic 行为

说明如何通过 __pydantic_config__ 类属性或 @with_config(ConfigDict(...)) 装饰器为标准库 dataclass 或 TypedDict 类型设置 Pydantic 配置，以控制其验证与序列化行为（@with_config 可避免在 TypedDict 中直接添加属性引发静态类型检查报错）。

## Prompt

当用户询问如何为标准库 dataclass 或 TypedDict 设置 Pydantic 配置时，说明存在两种等效方式：1) 在类定义中添加 __pydantic_config__ 类属性（ConfigDict 或普通字典）；2) 使用 @with_config(ConfigDict(...)) 装饰器（在 TypedDict 中直接添加 __pydantic_config__ 可能触发静态类型检查器报错，优先提示可改用 @with_config）。给出简洁代码示例并说明该配置会作用于该类型的验证与序列化行为。若用户实际针对 BaseModel、TypeAdapter 或 validate_call，应指出本技能不适用并引导至对应配置入口。

## Objective

说明如何通过 __pydantic_config__ 类属性或 @with_config 装饰器为标准库 dataclass 和 TypedDict 类型设置 Pydantic 配置。
## Applicable Signals

- 用户提到标准库 dataclass 或 TypedDict 与 Pydantic 配置结合使用
- 用户需要为非 BaseModel 的支持类型指定配置

## Contraindications

- 目标是 BaseModel 子类配置
- 需要 TypeAdapter 或 validate_call 的配置方式

## Intervention Moves

- 指出 __pydantic_config__ 类属性与 @with_config(ConfigDict(...)) 装饰器两种等效入口
- 给出在 dataclass 或 TypedDict 上使用 __pydantic_config__ 或 @with_config 的示例（说明 TypedDict 用 @with_config 可规避静态类型检查报错）
- 说明配置作用于该类型的验证与序列化行为

## Workflow Steps

- 确认目标类型是标准库 dataclass 或 TypedDict，而非 BaseModel
- 说明可通过 __pydantic_config__ 类属性或 @with_config(ConfigDict(...)) 装饰器设置配置
- 提供示例，并指出 TypedDict 使用 @with_config 可避免静态类型检查器报错
- 说明该配置影响该类型的验证与序列化行为

## Constraints

- 仅适用于标准库 dataclass 或 TypedDict 等非 BaseModel 支持类型（Pydantic dataclass 应改用 @dataclass(config=...)）
- 不覆盖 BaseModel、TypeAdapter、validate_call 的配置方式

## Cautions

- 若用户实际使用 BaseModel、Pydantic dataclass 或 TypeAdapter，应引导至对应配置入口，避免误用
- 在 TypedDict 中写 __pydantic_config__ 易触发静态类型检查错误，推荐改用 @with_config

## Output Contract

- 给出使用 __pydantic_config__ 类属性或 @with_config(ConfigDict(...)) 装饰器为标准库 dataclass/TypedDict 设置配置的说明与示例。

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

### Example 2

- Client/Input: 如何在不触发静态类型检查器报错的情况下为 TypedDict 设置配置？
- Therapist/Output: 使用 @with_config(ConfigDict(...)) 装饰器修饰 TypedDict：
```
from typing_extensions import TypedDict
from pydantic import ConfigDict, with_config

@with_config(ConfigDict(str_to_lower=True))
class Item(TypedDict):
    name: str
```
- Notes: 避免静态类型检查器报错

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

### Example 2

Input:

  如何在不触发静态类型检查器报错的情况下为 TypedDict 设置配置？

Output:

  使用 @with_config(ConfigDict(...)) 装饰器修饰 TypedDict（效果相同且可规避静态类型检查错误）。

Notes:

  @with_config 为标准库 dataclass/TypedDict 的另一种官方配置方式
