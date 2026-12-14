---
id: "1c23f12a-778b-5c08-ab3e-c39b1bb5323e"
name: "联合类型验证与模式选择"
description: "使用 Pydantic 的 Union 类型对输入进行验证，并根据场景选择 left-to-right 或 smart 模式，使仅需一个成员有效即可通过验证。适用于输入可能匹配多种类型之一、需要决定联合匹配模式的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "类型验证"
  - "模式选择"
triggers:
  - "输入可能匹配多种类型之一"
  - "需要决定使用 left-to-right 还是 smart 联合模式"
  - "需要为多候选类型建立联合验证"
---

# 联合类型验证与模式选择

使用 Pydantic 的 Union 类型对输入进行验证，并根据场景选择 left-to-right 或 smart 模式，使仅需一个成员有效即可通过验证。适用于输入可能匹配多种类型之一、需要决定联合匹配模式的场景。

## Prompt

为多候选类型输入建立可复用的联合验证流程：先确认输入只需一个成员有效，再选择 left-to-right 或 smart 模式，构建 Union 模型或 TypeAdapter，并说明所选模式及验证结果。

## Objective

为多候选类型输入建立可复用的联合验证流程并选定合适的匹配模式
## Applicable Signals

- 输入可能匹配多种类型之一
- 需要决定使用 left-to-right 还是 smart 联合模式

## Contraindications

- 所有字段都必须同时有效
- 需要按固定字段区分类型时（应改用判别联合）

## Intervention Moves

- 确认联合语义：仅需一个成员有效即可通过
- 选择 left-to-right 模式（按声明顺序尝试）或 smart 模式（按匹配质量选择）
- 构建 Union 模型或 TypeAdapter 并运行验证
- 记录所选模式及验证结果

## Workflow Steps

- 确认输入语义为“仅需一个成员有效”，否则改用其他验证结构
- 根据场景选择 left-to-right 或 smart 模式
- 构建 Union 模型或 TypeAdapter
- 运行验证并检查结果
- 输出所选模式说明与可运行代码

## Constraints

- 联合验证仅要求一个成员有效，不应要求全部成员同时有效
- 需要按固定字段区分类型时应改用判别联合

## Cautions

- 不同模式对多成员同时匹配时的选择结果不同，需明确说明所选模式

## Output Contract

- 可运行的 Union 模型或 TypeAdapter 及所选验证模式说明

## Triggers

- 输入可能匹配多种类型之一
- 需要决定使用 left-to-right 还是 smart 联合模式
- 需要为多候选类型建立联合验证
