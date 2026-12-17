---
id: "f7ac15c3-d649-5880-a975-fbe81321fe74"
name: "Pydantic dataclass 配置"
description: "使用 from pydantic.dataclasses import dataclass 与 @dataclass(config=ConfigDict(...)) 为 Pydantic dataclass 声明配置，并区分标准库 dataclass（__pydantic_config__/@with_config）。适用于数据结构以 Pydantic dataclass 定义的场景。"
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

使用 from pydantic.dataclasses import dataclass 与 @dataclass(config=ConfigDict(...)) 为 Pydantic dataclass 声明配置，并区分标准库 dataclass（__pydantic_config__/@with_config）。适用于数据结构以 Pydantic dataclass 定义的场景。

## Prompt

当数据结构使用 Pydantic dataclass（from pydantic.dataclasses import dataclass）定义且需要设定验证或序列化配置时，通过装饰器参数 @dataclass(config=ConfigDict(...))（或等价配置字典）声明配置，并验证生效。若目标实为标准库 @dataclasses.dataclass，则应改用 __pydantic_config__ 或 @with_config；若为 BaseModel，则改用 model_config。

## Objective

为 Pydantic dataclass 声明并应用配置
## Applicable Signals

- 数据结构以 Pydantic dataclass 定义
- 需要为 dataclass 设定验证或序列化配置

## Contraindications

- 目标类型是 BaseModel 而非 dataclass

## Intervention Moves

- 确认目标类型为 Pydantic dataclass
- 通过 from pydantic.dataclasses import dataclass 并传入 @dataclass(config=ConfigDict(...))
- 验证配置对验证与序列化行为生效

## Workflow Steps

- 确认数据结构通过 from pydantic.dataclasses import dataclass 定义（而非 BaseModel 或标准库 dataclass）。
- 在装饰器中声明 @dataclass(config=ConfigDict(...))。
- 验证配置对验证与序列化行为生效。

## Constraints

- 仅在目标类型为 Pydantic dataclass 时使用本技能
- 配置须通过 Pydantic @dataclass(config=ConfigDict(...)) 声明
- 区分标准库 dataclass：后者使用 __pydantic_config__ 或 @with_config，且 Pydantic dataclass 本身具有独立配置边界

## Cautions

- 若目标类型实为 BaseModel 或标准库 dataclass，应分别改用 model_config 或 __pydantic_config__/@with_config，避免混用配置载体

## Output Contract

- 带配置的 Pydantic dataclass 定义，且配置对验证与序列化行为生效。

## Triggers

- 数据结构以 Pydantic dataclass 定义
- 需要为 dataclass 设定验证或序列化配置
