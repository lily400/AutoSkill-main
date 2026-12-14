---
id: "5ab4b945-0a61-5f34-b612-0ad6a1a75315"
name: "联合类型判别失败错误处理"
description: "当可调用判别函数（Discriminator）返回 None 表示未找到判别值时，Pydantic 会抛出 union_tag_not_found 错误。本技能用于在判别器存在返回 None 分支时，正确捕获并处理该错误，确保判别器覆盖所有输入分支并提供明确的失败反馈。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "error-handling"
  - "union_tag_not_found"
triggers:
  - "判别函数存在返回 None 的分支"
  - "需要为未匹配输入提供明确错误"
  - "使用 Discriminator 可调用判别器验证联合类型"
examples:
  - input: "判别函数对非 int 且非 dict/BaseModel 的输入返回 None"
    output: "验证时抛出 union_tag_not_found 错误"
    notes: "返回 None 表示未找到判别值"
---

# 联合类型判别失败错误处理

当可调用判别函数（Discriminator）返回 None 表示未找到判别值时，Pydantic 会抛出 union_tag_not_found 错误。本技能用于在判别器存在返回 None 分支时，正确捕获并处理该错误，确保判别器覆盖所有输入分支并提供明确的失败反馈。

## Prompt

在实现可调用判别函数时，检查是否存在返回 None 的分支。若存在，明确该分支会触发 union_tag_not_found 错误，并在调用方捕获该错误、给出可读的失败信息；同时审查判别器是否覆盖所有预期输入分支。

## Objective

在判别器无法确定标签时正确抛出并处理 union_tag_not_found 错误
## Applicable Signals

- 判别函数存在返回 None 的分支
- 需要为未匹配输入提供明确错误

## Contraindications

- 判别函数保证对所有输入返回有效标签时无需额外处理

## Intervention Moves

- 检查判别函数是否对所有输入返回有效标签
- 确认返回 None 时触发 union_tag_not_found
- 在调用方捕获该错误并给出可读信息

## Workflow Steps

- 审查可调用判别函数的所有返回分支，识别返回 None 的路径
- 确认该路径会触发 union_tag_not_found 错误
- 在验证调用处捕获该错误并转换为可读的失败反馈
- 补充或调整判别器以覆盖预期输入分支

## Constraints

- 判别函数返回 None 时必须视为未找到判别值
- 错误处理不得吞掉 union_tag_not_found 而不提供反馈

## Cautions

- 若判别器遗漏输入分支，将导致本可验证的输入报错

## Output Contract

- 捕获 union_tag_not_found 并给出可读错误信息

## Example Therapist Responses

### Example 1

- Client/Input: 判别函数对非 int 且非 dict/BaseModel 的输入返回 None
- Therapist/Output: 验证时抛出 union_tag_not_found 错误
- Notes: 返回 None 表示未找到判别值

## Triggers

- 判别函数存在返回 None 的分支
- 需要为未匹配输入提供明确错误
- 使用 Discriminator 可调用判别器验证联合类型

## Examples

### Example 1

Input:

  判别函数对非 int 且非 dict/BaseModel 的输入返回 None

Output:

  验证时抛出 union_tag_not_found 错误

Notes:

  返回 None 表示未找到判别值
