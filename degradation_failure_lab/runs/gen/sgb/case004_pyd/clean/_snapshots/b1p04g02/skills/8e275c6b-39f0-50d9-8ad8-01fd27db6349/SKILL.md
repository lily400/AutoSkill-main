---
id: "8e275c6b-39f0-50d9-8ad8-01fd27db6349"
name: "Union 精确度匹配选择"
description: "在 Pydantic 联合类型校验中，按 exactness 评分规则（精确类型匹配 > strict 模式可成功 > lax 模式可成功）为各候选成员打分，并选出最佳匹配成员。适用于联合类型有多个成员可能通过校验、需要判定最终命中哪个成员时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "exactness"
  - "member_selection"
triggers:
  - "联合类型有多个成员可能通过校验"
  - "需要判定哪个成员是最佳匹配"
  - "需要解释联合类型最终命中哪个成员"
examples:
  - input: "联合类型 float | int，输入为 int 值"
    output: "最佳匹配为 int 成员，依据：精确类型匹配（最高档）"
    notes: "精确类型匹配优先于 strict/lax 可成功"
---

# Union 精确度匹配选择

在 Pydantic 联合类型校验中，按 exactness 评分规则（精确类型匹配 > strict 模式可成功 > lax 模式可成功）为各候选成员打分，并选出最佳匹配成员。适用于联合类型有多个成员可能通过校验、需要判定最终命中哪个成员时。

## Prompt

当联合类型存在多个可能通过的成员时，对每个成员按 exactness 三档评分：1) 精确类型匹配（如 int 输入对 float | int 联合中的 int 成员）；2) 在 strict 模式下校验可成功；3) 在 lax 模式下校验可成功。取最高分档位作为该成员得分，选择得分最高的成员作为最佳匹配，并说明其评分依据。

## Objective

按 exactness 评分规则选出联合类型的最佳匹配成员
## Applicable Signals

- 联合类型有多个成员可能通过校验
- 需要判定哪个成员是最佳匹配

## Contraindications

- 非联合类型校验
- 已明确唯一成员无需比较

## Intervention Moves

- 对每个联合成员判定是否构成精确类型匹配
- 判定成员在 strict 模式下是否可成功校验
- 判定成员在 lax 模式下是否可成功校验
- 按三档评分取最高分并选出最佳匹配成员

## Workflow Steps

- 枚举联合类型的所有候选成员
- 对每个成员判定 exactness 档位：精确类型匹配 > strict 模式可成功 > lax 模式可成功
- 为每个成员赋予其命中的最高档位得分
- 选择得分最高的成员作为最佳匹配
- 输出选定成员及其 exactness 评分依据

## Constraints

- 评分档位顺序固定：精确类型匹配高于 strict 模式可成功，strict 高于 lax
- 仅依据 exactness 评分选择，不引入其他选择标准

## Cautions

- 当多个成员处于同一档位时，需说明并列情况而非臆断唯一最佳匹配

## Output Contract

- 选定的最佳匹配成员及其 exactness 评分依据

## Example Therapist Responses

### Example 1

- Client/Input: 联合类型 float | int，输入为 int 值
- Therapist/Output: 最佳匹配为 int 成员，依据：精确类型匹配（最高档）
- Notes: 精确类型匹配优先于 strict/lax 可成功

## Triggers

- 联合类型有多个成员可能通过校验
- 需要判定哪个成员是最佳匹配
- 需要解释联合类型最终命中哪个成员

## Examples

### Example 1

Input:

  联合类型 float | int，输入为 int 值

Output:

  最佳匹配为 int 成员，依据：精确类型匹配（最高档）

Notes:

  精确类型匹配优先于 strict/lax 可成功
