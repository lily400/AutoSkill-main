---
id: "da84f2cd-edb8-5cb4-9059-7b28a6575f38"
name: "Pydantic 配置边界识别与传播控制"
description: "区分 Pydantic 模型 / Pydantic dataclass 的独立配置边界（父配置不传播）与未自带配置的标准库 dataclass / TypedDict（从字典输入构造时接受父配置传播），防止将两者规则混淆。适用于设计嵌套配置或排查传播边界时。"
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

区分 Pydantic 模型 / Pydantic dataclass 的独立配置边界（父配置不传播）与未自带配置的标准库 dataclass / TypedDict（从字典输入构造时接受父配置传播），防止将两者规则混淆。适用于设计嵌套配置或排查传播边界时。

## Prompt

当需要为嵌套的 Pydantic 模型或 dataclass 设置配置，或发现字段注解中的配置未按预期生效时，使用本参考技能。

核心规则：
- **Pydantic 模型（BaseModel）与 Pydantic dataclass（`pydantic.dataclasses.dataclass`）**：父配置**不会传播**，各自拥有独立的“配置边界”。
- **标准库 dataclass 与 TypedDict**：若未自带配置（`__pydantic_config__` 或 `@with_config`），在父模型从字典/原始输入构造时会接受父配置传播；若已自带配置则保持自身边界、不接受传播。（注：冻结源文未规定传入已构造标准库实例时的重校验传播行为，属 UNKNOWN 边界。）

执行要点：
1. 定位涉及配置的模型或 dataclass，逐一列出各自的配置来源（如 ConfigDict）。
2. 区分嵌套子类型属于 Pydantic 类型（BaseModel / Pydantic dataclass，绝不传播）还是标准库 dataclass / TypedDict（仅在未自带配置且由字典输入构造时传播）。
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
- 确认外层配置不会传播到嵌套 BaseModel 或 Pydantic dataclass；若为未设配置的标准库 dataclass/TypedDict 则说明其在字典输入构造下可接受父配置传播（已设自身配置则否）
- 在需要该配置的每个模型或 dataclass 上显式声明配置项

## Workflow Steps

- 定位涉及配置的模型或 dataclass，列出各自的配置来源
- 判断目标配置是否仅位于外层字段注解或外层类型上
- 若子类型为 BaseModel 或 Pydantic dataclass，确认父配置不会传播，在其自身定义显式声明配置
- 若子类型为标准库 dataclass 或 TypedDict，核对是否已设 __pydantic_config__/@with_config（未设则在字典输入下受父配置传播，已构造实例传播行为属 UNKNOWN）
- 输出配置边界清单与需显式声明的配置项

## Constraints

- 仅依据配置边界规则判断传播行为，不假设配置会自动继承
- 对每个需要配置的模型或 dataclass 单独显式声明

## Cautions

- 切勿将 Pydantic dataclass（不传播）与未配置的标准库 dataclass/TypedDict（字典输入下会传播）混为一谈；已构造实例是否重校验在源文中未说明（UNKNOWN）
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
