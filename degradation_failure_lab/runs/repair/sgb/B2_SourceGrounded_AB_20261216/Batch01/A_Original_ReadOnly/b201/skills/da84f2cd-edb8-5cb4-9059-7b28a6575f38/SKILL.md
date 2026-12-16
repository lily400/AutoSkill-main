---
id: "da84f2cd-edb8-5cb4-9059-7b28a6575f38"
name: "Pydantic 配置边界识别与传播控制"
description: "识别 Pydantic 模型与 dataclass 的配置边界，判断字段注解中的配置是否会传播到嵌套类型，并在需要时显式声明配置。适用于为模型或 dataclass 设计配置、排查配置未生效问题时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "配置管理"
  - "配置边界"
  - "模型设计"
triggers:
  - "需要为嵌套模型或 dataclass 设置配置"
  - "发现字段注解中的配置未按预期生效"
  - "排查配置在模型之间未传播的问题"
examples:
  - input: "外层模型在字段注解中设置了配置，嵌套模型未生效"
    output: "指出配置不会传播，需在嵌套模型自身配置中显式声明对应配置项"
    notes: "每个模型拥有自己的配置边界"
---

# Pydantic 配置边界识别与传播控制

识别 Pydantic 模型与 dataclass 的配置边界，判断字段注解中的配置是否会传播到嵌套类型，并在需要时显式声明配置。适用于为模型或 dataclass 设计配置、排查配置未生效问题时。

## Prompt

当需要为嵌套的 Pydantic 模型或 dataclass 设置配置，或发现字段注解中的配置未按预期生效时，使用本参考技能。

核心规则：对于 Pydantic 模型和 dataclass，配置不会传播；每个模型拥有自己的“配置边界”。

执行要点：
1. 定位涉及配置的模型或 dataclass，逐一列出各自的配置来源（如 ConfigDict）。
2. 判断目标配置是否位于外层字段注解或外层类型上；若是，确认它不会自动传播到嵌套模型或 dataclass。
3. 对每个需要该配置的嵌套模型或 dataclass，在其自身配置中显式声明对应配置项。
4. 输出每个模型/dataclass 的配置边界清单，以及需显式声明的配置项。

不要将本技能用于与 Pydantic 配置无关的普通类型注解问题。

## Objective

正确判断并控制 Pydantic 配置在模型与 dataclass 之间的传播边界
## Applicable Signals

- 为嵌套模型或 dataclass 设置配置
- 字段注解中的配置未按预期生效
- 怀疑配置未传播到嵌套类型

## Contraindications

- 与 Pydantic 配置无关的普通类型注解问题

## Intervention Moves

- 识别每个模型或 dataclass 的配置边界
- 确认配置不会从外层字段注解传播到嵌套模型或 dataclass
- 在需要该配置的每个模型或 dataclass 上显式声明配置项

## Workflow Steps

- 定位涉及配置的模型或 dataclass，列出各自的配置来源
- 判断目标配置是否仅位于外层字段注解或外层类型上
- 确认该配置不会自动传播到嵌套模型或 dataclass
- 对每个需要该配置的嵌套模型或 dataclass 显式声明对应配置项
- 输出配置边界清单与需显式声明的配置项

## Constraints

- 仅依据配置边界规则判断传播行为，不假设配置会自动继承
- 对每个需要配置的模型或 dataclass 单独显式声明

## Cautions

- 配置边界规则针对 Pydantic 模型与 dataclass；其他支持配置的类型需另行确认
- 不要将配置未生效问题误判为普通类型注解问题

## Output Contract

- 明确每个模型/dataclass 的配置边界及需显式声明的配置项

## Example Therapist Responses

### Example 1

- Client/Input: 外层模型在字段注解中设置了配置，嵌套模型未生效
- Therapist/Output: 指出配置不会传播，需在嵌套模型自身配置中显式声明对应配置项
- Notes: 每个模型拥有自己的配置边界

## Triggers

- 需要为嵌套模型或 dataclass 设置配置
- 发现字段注解中的配置未按预期生效
- 排查配置在模型之间未传播的问题

## Examples

### Example 1

Input:

  外层模型在字段注解中设置了配置，嵌套模型未生效

Output:

  指出配置不会传播，需在嵌套模型自身配置中显式声明对应配置项

Notes:

  每个模型拥有自己的配置边界
