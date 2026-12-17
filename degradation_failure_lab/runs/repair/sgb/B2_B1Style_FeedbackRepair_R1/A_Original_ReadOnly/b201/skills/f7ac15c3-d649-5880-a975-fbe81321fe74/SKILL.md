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

当数据结构以 Pydantic dataclass 定义且需要设定验证或序列化配置时，使用本技能：在 dataclass 定义处声明配置，并确认配置生效。若目标类型是 BaseModel 而非 dataclass，则改用模型类配置路径。

## Objective

为 Pydantic dataclass 声明并应用配置
## Applicable Signals

- 数据结构以 Pydantic dataclass 定义
- 需要为 dataclass 设定验证或序列化配置

## Contraindications

- 目标类型是 BaseModel 而非 dataclass

## Intervention Moves

- 确认目标类型为 Pydantic dataclass
- 在 dataclass 定义处声明所需配置
- 验证配置对验证与序列化行为生效

## Workflow Steps

- 确认数据结构以 Pydantic dataclass 定义，而非 BaseModel。
- 在 dataclass 定义处声明所需配置。
- 验证配置对验证与序列化行为生效。

## Constraints

- 仅在目标类型为 Pydantic dataclass 时使用本技能
- 配置须在 dataclass 定义处声明

## Cautions

- 若目标类型实为 BaseModel，应改用模型类配置路径，避免混用配置载体

## Output Contract

- 带配置的 Pydantic dataclass 定义，且配置对验证与序列化行为生效。

## Triggers

- 数据结构以 Pydantic dataclass 定义
- 需要为 dataclass 设定验证或序列化配置
