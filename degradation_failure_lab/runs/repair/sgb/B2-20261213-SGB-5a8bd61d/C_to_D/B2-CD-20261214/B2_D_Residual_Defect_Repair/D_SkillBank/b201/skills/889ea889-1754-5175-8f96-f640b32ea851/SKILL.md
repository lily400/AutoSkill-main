---
id: "889ea889-1754-5175-8f96-f640b32ea851"
name: "Pydantic 模型配置应用"
description: "通过 ConfigDict 为 Pydantic 模型声明行为配置（如 str_to_lower），使配置在模型实例化与验证时生效。适用于需要统一控制模型验证/序列化行为的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "ConfigDict"
  - "model_config"
  - "模型配置"
triggers:
  - "需要为模型设置统一行为配置"
  - "需要字段级转换如 str_to_lower"
  - "需要在模型定义阶段声明验证/序列化行为"
examples:
  - input: "为模型设置 str_to_lower=True 并实例化传入大写字符串字段"
    output: "实例化后字段值被转换为小写，配置生效"
    notes: "配置在模型定义处声明"
---

# Pydantic 模型配置应用

通过 ConfigDict 为 Pydantic 模型声明行为配置（如 str_to_lower），使配置在模型实例化与验证时生效。适用于需要统一控制模型验证/序列化行为的场景。

## Prompt

在 Pydantic 模型类中声明 model_config = ConfigDict(...)，按需设置配置项（如 str_to_lower=True）。确认配置作用于该模型自身的验证与序列化流程，并在实例化时验证配置已生效。若目标类型为 stdlib 类型（dataclass、TypedDict）且其自身已设置配置，则不要覆盖其配置。

## Objective

为 Pydantic 模型声明并应用 ConfigDict 配置项
## Applicable Signals

- 模型需要统一的行为配置
- 需要字段级转换如 str_to_lower
- 配置应在模型定义处集中声明

## Contraindications

- 配置需按实例动态变化
- 目标对象非 Pydantic 模型
- 目标 stdlib 类型已自带配置且不应被覆盖

## Intervention Moves

- 在模型类中声明 model_config = ConfigDict(...)
- 按需设置配置项（如 str_to_lower=True）
- 实例化模型并确认配置生效

## Workflow Steps

- 确认目标为 Pydantic 模型且需要统一行为配置
- 在模型类中声明 model_config = ConfigDict(...) 并设置所需配置项
- 实例化模型，验证配置在验证/序列化中生效

## Constraints

- 配置以声明式方式写在模型定义处
- 对 stdlib 类型（dataclass、TypedDict）配置会传播，除非该类型已设置自身配置

## Cautions

- 不要用该技能处理需按实例动态变化的配置
- 避免覆盖 stdlib 类型已有的自身配置

## Output Contract

- 模型定义中包含 model_config = ConfigDict(...) 且实例化时配置生效

## Example Therapist Responses

### Example 1

- Client/Input: 为模型设置 str_to_lower=True 并实例化传入大写字符串字段
- Therapist/Output: 实例化后字段值被转换为小写，配置生效
- Notes: 配置在模型定义处声明

## Triggers

- 需要为模型设置统一行为配置
- 需要字段级转换如 str_to_lower
- 需要在模型定义阶段声明验证/序列化行为

## Examples

### Example 1

Input:

  为模型设置 str_to_lower=True 并实例化传入大写字符串字段

Output:

  实例化后字段值被转换为小写，配置生效

Notes:

  配置在模型定义处声明
