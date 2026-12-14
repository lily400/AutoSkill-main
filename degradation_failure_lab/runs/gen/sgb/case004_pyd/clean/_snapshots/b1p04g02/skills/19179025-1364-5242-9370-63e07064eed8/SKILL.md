---
id: "19179025-1364-5242-9370-63e07064eed8"
name: "联合类型验证模式选择"
description: "在 Pydantic 中为 Union 字段选择 left-to-right 或 smart 验证模式，并说明各模式下成员匹配顺序与结果差异；用于定义含 Union 字段的模型或排查联合字段意外类型转换。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "validation_mode"
  - "model_design"
triggers:
  - "定义含 Union 字段的模型"
  - "联合字段出现意外的类型转换结果"
  - "需要控制联合字段解析优先级"
examples:
  - input: "Union[int, str] 字段在 left-to-right 模式下输入 '456'"
    output: "匹配到首个成员 int，结果为 int 类型；如需保留字符串应调整成员顺序或改用 smart 模式"
    notes: "lax 模式下数值字符串可被 int 成员接受"
---

# 联合类型验证模式选择

在 Pydantic 中为 Union 字段选择 left-to-right 或 smart 验证模式，并说明各模式下成员匹配顺序与结果差异；用于定义含 Union 字段的模型或排查联合字段意外类型转换。

## Prompt

针对含 Union 字段的模型，先确认当前验证模式（left-to-right 或 smart），再按成员顺序推演输入会匹配到哪个成员，指出可能的意外类型转换，最后明确选定模式并说明成员匹配顺序与预期输出类型。

## Objective

为 Union 字段选定合适的验证模式并预测成员匹配结果
## Applicable Signals

- 模型字段声明为 Union 类型
- 输入值被解析成非预期成员类型
- 需要明确联合成员的尝试顺序

## Contraindications

- 字段类型单一无需联合
- 仅需序列化输出不涉及验证

## Intervention Moves

- 确认当前验证模式
- 按成员声明顺序推演匹配结果
- 识别 lax 模式下跨成员的类型转换
- 明确选定模式并记录预期输出类型

## Workflow Steps

- 确认 Union 字段的成员列表及其声明顺序
- 确认当前验证模式（left-to-right 或 smart）
- 按顺序推演给定输入会匹配到的成员，注意 lax 模式下数值字符串可被 int 成员接受
- 指出与直觉不符的匹配结果及其原因
- 明确选定验证模式，并说明成员匹配顺序与预期输出类型

## Constraints

- 结论必须基于成员声明顺序与实际验证模式
- 需显式说明 lax 模式下的隐式类型转换风险

## Cautions

- left-to-right 模式下先声明的成员优先，可能导致 id 被解析为 int 而非 str 等意外结果

## Output Contract

- 明确指定验证模式并说明成员匹配顺序与预期输出类型

## Example Therapist Responses

### Example 1

- Client/Input: Union[int, str] 字段在 left-to-right 模式下输入 '456'
- Therapist/Output: 匹配到首个成员 int，结果为 int 类型；如需保留字符串应调整成员顺序或改用 smart 模式
- Notes: lax 模式下数值字符串可被 int 成员接受

## Triggers

- 定义含 Union 字段的模型
- 联合字段出现意外的类型转换结果
- 需要控制联合字段解析优先级

## Examples

### Example 1

Input:

  Union[int, str] 字段在 left-to-right 模式下输入 '456'

Output:

  匹配到首个成员 int，结果为 int 类型；如需保留字符串应调整成员顺序或改用 smart 模式

Notes:

  lax 模式下数值字符串可被 int 成员接受
