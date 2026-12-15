---
id: "6896380c-203b-557b-8d9c-dce4043f392d"
name: "Pydantic 模型配置声明"
description: "在 Pydantic 模型上通过 model_config 类属性集中声明配置，以控制该模型的验证与序列化行为。适用于需要为 BaseModel 子类统一设定配置项的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "model_config"
  - "ConfigDict"
  - "模型配置"
  - "声明式配置"
triggers:
  - "需要为 BaseModel 子类设定配置"
  - "配置项需随模型类集中管理"
  - "需要控制模型的验证或序列化行为"
examples:
  - input: "需要为一个 BaseModel 子类集中设定配置项"
    output: "在模型类体内声明 model_config = ConfigDict(...) 的模型类定义"
    notes: "配置随模型类集中管理"
---

# Pydantic 模型配置声明

在 Pydantic 模型上通过 model_config 类属性集中声明配置，以控制该模型的验证与序列化行为。适用于需要为 BaseModel 子类统一设定配置项的场景。

## Prompt

在模型类体内通过 model_config 声明配置。BaseModel 子类继承父类 model_config。子类声明配置时，与父类配置合并；保留未覆盖的父键，子类显式设置的同名键覆盖父值。多基类模型的配置行为目前不遵循 Python MRO；本段没有给出通用合并次序。

## Objective

为 Pydantic 模型集中声明并应用配置项
## Applicable Signals

- 目标类型是 BaseModel 子类
- 配置需要随模型类定义一起维护
- 需要统一控制该模型的验证与序列化行为

## Contraindications

- 配置仅作用于单次调用而非模型类
- 目标类型不是 Pydantic 模型

## Intervention Moves

- 在模型类体内声明 model_config 类属性
- 使用 ConfigDict 承载配置项
- 通过构造实例或触发验证确认配置生效

## Workflow Steps

- 确认目标类型为 Pydantic 模型（BaseModel 子类）
- 在模型类体内声明 model_config 类属性
- 用 ConfigDict 填入子类配置，核对继承或合并后的实际配置。
- 构造实例或触发验证，确认配置按预期生效

## Constraints

- 配置必须声明在模型类级别，而非单次调用级别
- 仅适用于 Pydantic 模型，不适用于其他配置载体

## Cautions

- 多基类不得依普通 Python MRO 推导配置优先级；无依据的次序标记 UNKNOWN。

## Output Contract

- 输出模型配置及来源。父类 extra='allow', str_to_lower=False，子类 str_to_lower=True 时，合并结果为 extra='allow', str_to_lower=True。

## Example Therapist Responses

### Example 1

- Client/Input: 需要为一个 BaseModel 子类集中设定配置项
- Therapist/Output: 在模型类体内声明 model_config = ConfigDict(...) 的模型类定义
- Notes: 配置随模型类集中管理

## Triggers

- 需要为 BaseModel 子类设定配置
- 配置项需随模型类集中管理
- 需要控制模型的验证或序列化行为

## Examples

### Example 1

Input:

  需要为一个 BaseModel 子类集中设定配置项

Output:

  在模型类体内声明 model_config = ConfigDict(...) 的模型类定义

Notes:

  配置随模型类集中管理
