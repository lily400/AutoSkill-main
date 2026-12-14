---
id: "7dae7b72-0ebf-5171-be0b-1b304eca8d79"
name: "Union 验证模式选择"
description: "在 Pydantic 中为 Union 字段选择并配置验证模式（left_to_right 或 smart），以控制成员匹配顺序与结果类型。适用于需要明确 Union 解析行为、避免意外类型转换的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "validation_mode"
  - "left_to_right"
  - "smart"
triggers:
  - "定义含 Union 字段的模型且需控制匹配顺序"
  - "出现 lax 模式下类型被意外转换的问题"
  - "需要明确 Union 解析行为"
examples:
  - input: "Union[int, str] 字段，输入数字字符串 '456'，使用 left_to_right 模式"
    output: "id 被解析为 int 类型（456），因 int 成员优先匹配"
    notes: "展示 left_to_right 可能产生意外类型转换"
---

# Union 验证模式选择

在 Pydantic 中为 Union 字段选择并配置验证模式（left_to_right 或 smart），以控制成员匹配顺序与结果类型。适用于需要明确 Union 解析行为、避免意外类型转换的场景。

## Prompt

当模型包含 Union 字段且需要控制成员匹配顺序或结果类型时，按以下步骤执行：
1. 确认目标字段确为 Union 类型，并列出各成员类型及其顺序。
2. 判断默认 smart 模式是否已满足需求；若无歧义，保持默认即可。
3. 若需要按声明顺序优先匹配（例如 lax 模式下数字字符串应优先匹配 int 成员），显式设置 union_mode='left_to_right'。
4. 用代表性输入（如 int 与数字字符串）验证结果类型是否符合预期，注意 left_to_right 可能产生意外类型转换。
5. 记录所选模式及理由，交付配置明确的模型字段。

## Objective

为 Union 字段选定并应用正确的验证模式，确保成员匹配结果符合预期
## Applicable Signals

- 模型字段为 Union 类型
- lax 模式下输入被意外转换为非预期类型
- 需要按声明顺序优先匹配成员

## Contraindications

- 字段类型非 Union
- 仅需默认 smart 行为且无歧义

## Intervention Moves

- 列出 Union 成员及顺序
- 评估默认 smart 模式是否足够
- 必要时显式设置 union_mode='left_to_right'
- 用代表性输入验证结果类型

## Workflow Steps

- 确认字段为 Union 并列出成员类型与顺序
- 判断默认 smart 模式是否满足需求
- 如需按顺序优先匹配则设置 union_mode='left_to_right'
- 用代表性输入验证结果类型符合预期
- 记录所选模式及理由并交付配置

## Constraints

- 仅在字段确为 Union 时应用
- 显式设置 left_to_right 时须说明其可能带来的意外类型转换风险

## Cautions

- left_to_right 模式下 lax 输入可能优先匹配靠前成员，导致结果类型与直觉不符
- Pydantic >=2 默认使用 smart 模式，改动前应确认版本行为

## Output Contract

- 模型字段配置了明确的 union_mode 并验证结果符合预期类型

## Example Therapist Responses

### Example 1

- Client/Input: Union[int, str] 字段，输入数字字符串 '456'，使用 left_to_right 模式
- Therapist/Output: id 被解析为 int 类型（456），因 int 成员优先匹配
- Notes: 展示 left_to_right 可能产生意外类型转换

## Triggers

- 定义含 Union 字段的模型且需控制匹配顺序
- 出现 lax 模式下类型被意外转换的问题
- 需要明确 Union 解析行为

## Examples

### Example 1

Input:

  Union[int, str] 字段，输入数字字符串 '456'，使用 left_to_right 模式

Output:

  id 被解析为 int 类型（456），因 int 成员优先匹配

Notes:

  展示 left_to_right 可能产生意外类型转换
