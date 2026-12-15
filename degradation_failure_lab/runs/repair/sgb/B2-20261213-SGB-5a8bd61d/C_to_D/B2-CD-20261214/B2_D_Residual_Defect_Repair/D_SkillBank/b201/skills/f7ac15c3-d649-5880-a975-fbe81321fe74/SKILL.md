---
id: "f7ac15c3-d649-5880-a975-fbe81321fe74"
name: "Pydantic dataclass 配置"
description: "在 Pydantic dataclass 上声明并应用配置，以控制其验证与序列化行为；适用于数据结构以 Pydantic dataclass 形式定义的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "dataclass"
  - "配置"
  - "验证"
  - "序列化"
triggers:
  - "数据结构以 Pydantic dataclass 定义"
  - "需要为 dataclass 设定验证或序列化配置"
---

# Pydantic dataclass 配置

在 Pydantic dataclass 上声明并应用配置，以控制其验证与序列化行为；适用于数据结构以 Pydantic dataclass 形式定义的场景。

## Prompt

使用 pydantic.dataclasses.dataclass 的 @dataclass(config=ConfigDict(str_max_length=10, validate_assignment=True))。开启赋值验证后，给 name 赋超过 10 个字符的值会触发 ValidationError，字段错误为 string_too_long。BaseModel 和标准库 dataclass 分别使用自己的入口。

## Objective

为 Pydantic dataclass 声明并应用配置
## Applicable Signals

- 数据结构以 Pydantic dataclass 定义
- 需要为 dataclass 设定验证或序列化配置

## Contraindications

- 目标类型是 BaseModel 而非 dataclass

## Intervention Moves

- 确认目标类型为 Pydantic dataclass
- 在 Pydantic dataclass 的装饰器 config 中声明所需配置。
- 验证配置对验证与序列化行为生效

## Workflow Steps

- 确认数据结构以 Pydantic dataclass 定义，而非 BaseModel。
- 用 @dataclass(config=ConfigDict(...)) 声明字段约束和所需赋值验证。
- 按配置确认长度边界及超出时的 ValidationError。

## Constraints

- 仅在目标类型为 Pydantic dataclass 时使用本技能
- 此示例的赋值校验依赖 validate_assignment=True；10 字符是例示上限。

## Cautions

- 若目标类型实为 BaseModel，应改用模型类配置路径，避免混用配置载体

## Output Contract

- 输出带 config 的定义，说明字段约束与赋值验证的关系。

## Triggers

- 数据结构以 Pydantic dataclass 定义
- 需要为 dataclass 设定验证或序列化配置
