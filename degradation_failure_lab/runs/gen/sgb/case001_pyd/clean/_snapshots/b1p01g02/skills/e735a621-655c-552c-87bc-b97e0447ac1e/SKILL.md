---
id: "e735a621-655c-552c-87bc-b97e0447ac1e"
name: "使用 ValidationInfo 获取校验上下文"
description: "在 Pydantic 字段或模型校验器中声明可选的 ValidationInfo 参数，以读取已校验数据、用户自定义 context、当前校验模式（python/json/strings）及当前字段名。适用于校验逻辑需要依赖上下文信息而非仅当前字段值的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validator"
  - "ValidationInfo"
  - "context"
triggers:
  - "校验器需要读取已校验的其他字段数据"
  - "校验逻辑依赖用户自定义 context"
  - "需要区分 python/json/strings 校验模式"
  - "需要获取当前字段名"
examples:
  - input: "字段校验器需要访问已校验的其他字段数据"
    output: "在校验器签名中声明 ValidationInfo 参数，并通过 info.data 读取已校验数据"
    notes: "可作为 after 模型校验器示例的替代方案"
---

# 使用 ValidationInfo 获取校验上下文

在 Pydantic 字段或模型校验器中声明可选的 ValidationInfo 参数，以读取已校验数据、用户自定义 context、当前校验模式（python/json/strings）及当前字段名。适用于校验逻辑需要依赖上下文信息而非仅当前字段值的场景。

## Prompt

当校验器需要访问上下文信息时，在字段或模型校验器可调用对象（所有模式）中额外声明一个 ValidationInfo 参数。通过该参数读取所需属性：data（已校验数据，字段校验器可用）、context（用户自定义上下文）、mode（'python'/'json'/'strings'）以及 field_name（字段校验器可用）。仅在校验逻辑确实依赖这些信息时才注入该参数；若仅依赖当前字段值则无需使用。

## Objective

让校验器安全访问校验上下文信息
## Applicable Signals

- 校验器需要读取已校验的其他字段数据
- 校验逻辑依赖用户自定义 context
- 需要区分 python/json/strings 校验模式

## Contraindications

- 校验仅依赖当前字段值即可完成
- 不需要任何上下文信息

## Intervention Moves

- 在校验器可调用对象签名中声明可选的 ValidationInfo 参数
- 通过 info.data 读取已校验数据（字段校验器）
- 通过 info.context 读取用户自定义上下文
- 通过 info.mode 判断当前校验模式
- 通过 info.field_name 获取当前字段名（字段校验器）

## Workflow Steps

- 判断校验逻辑是否需要上下文信息（已校验数据、context、mode、field_name）
- 若需要，在校验器函数签名中额外声明 ValidationInfo 参数
- 在函数体内通过该参数读取所需属性
- 确保仅在字段校验器中使用 data 与 field_name 等字段级属性

## Constraints

- ValidationInfo 参数为可选，仅在需要上下文时声明
- data 与 field_name 属性仅适用于字段校验器

## Cautions

- 不要为仅依赖当前字段值的校验器无谓注入 ValidationInfo

## Output Contract

- 校验器函数签名包含 ValidationInfo 参数并能正确读取所需属性

## Example Therapist Responses

### Example 1

- Client/Input: 字段校验器需要访问已校验的其他字段数据
- Therapist/Output: 在校验器签名中声明 ValidationInfo 参数，并通过 info.data 读取已校验数据
- Notes: 可作为 after 模型校验器示例的替代方案

## Triggers

- 校验器需要读取已校验的其他字段数据
- 校验逻辑依赖用户自定义 context
- 需要区分 python/json/strings 校验模式
- 需要获取当前字段名

## Examples

### Example 1

Input:

  字段校验器需要访问已校验的其他字段数据

Output:

  在校验器签名中声明 ValidationInfo 参数，并通过 info.data 读取已校验数据

Notes:

  可作为 after 模型校验器示例的替代方案
