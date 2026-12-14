---
id: "735ee277-07d4-5548-b3a0-b37e5b4b5125"
name: "Union 左到右模式验证"
description: "按声明顺序依次尝试 Union 成员：精确类型匹配立即返回，否则返回最左侧的 strict 匹配，再否则返回最左侧的 lax 匹配，全部失败则返回所有错误。适用于需要确定性顺序优先的 Union 验证。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "left-to-right"
  - "validation"
triggers:
  - "需要可预测的按顺序优先的 Union 解析"
  - "Union 成员为标量或简单类型"
  - "希望精确类型匹配时立即短路返回"
examples:
  - input: "Union[int, str] 输入精确匹配 int 的值"
    output: "立即返回 int 成员，不再尝试 str"
    notes: "精确类型匹配短路"
  - input: "无精确匹配但存在多个 strict 匹配"
    output: "返回最左侧的 strict 匹配"
    notes: "顺序优先"
  - input: "所有成员均验证失败"
    output: "返回全部错误"
    notes: "汇总错误"
---

# Union 左到右模式验证

按声明顺序依次尝试 Union 成员：精确类型匹配立即返回，否则返回最左侧的 strict 匹配，再否则返回最左侧的 lax 匹配，全部失败则返回所有错误。适用于需要确定性顺序优先的 Union 验证。

## Prompt

当需要按声明顺序优先解析 Union 时使用本技能。按以下顺序执行：1) 从左到右依次尝试每个 Union 成员；2) 若某成员以精确类型匹配成功，立即返回该成员，不再尝试后续成员；3) 若没有精确匹配但至少有一个成员以 strict 模式成功，返回最左侧的 strict 匹配；4) 若仅有 lax 模式成功，返回最左侧的 lax 匹配；5) 若所有成员均失败，返回全部错误。不要在此模式下引入按字段匹配度择优的评分逻辑。

## Objective

按声明顺序与匹配严格度优先返回 Union 成员验证结果
## Applicable Signals

- 需要确定性、顺序优先的 Union 解析结果
- 成员类型简单、可依赖声明顺序表达优先级
- 期望精确匹配时立即返回而不继续尝试

## Contraindications

- 需要按字段匹配度择优时（应使用智能模式）
- 需要 discriminated union 快速分派时

## Intervention Moves

- 按声明顺序从左到右尝试成员
- 精确类型匹配成功即立即返回
- 无精确匹配时取最左侧 strict 匹配
- 仅有 lax 匹配时取最左侧 lax 匹配
- 全部失败时汇总返回所有错误

## Workflow Steps

- 从左到右依次尝试每个 Union 成员
- 若某成员以精确类型匹配成功，立即返回该成员并停止
- 若无精确匹配但存在 strict 匹配，返回最左侧的 strict 匹配
- 若仅有 lax 模式匹配，返回最左侧的 lax 匹配
- 若所有成员均验证失败，返回全部错误

## Constraints

- 严格遵循声明顺序作为优先级
- 精确匹配必须短路，不再尝试后续成员
- tie 处理遵循 strict 优先于 lax、最左侧优先

## Cautions

- 顺序敏感：调整成员声明顺序会改变解析结果
- 对复杂模型成员，顺序优先可能不如智能模式或 discriminated union 合适

## Output Contract

- 返回首个精确匹配成员，或最左侧 strict 匹配，或最左侧 lax 匹配；若全部失败则返回所有错误。

## Example Therapist Responses

### Example 1

- Client/Input: Union[int, str] 输入精确匹配 int 的值
- Therapist/Output: 立即返回 int 成员，不再尝试 str
- Notes: 精确类型匹配短路

### Example 2

- Client/Input: 无精确匹配但存在多个 strict 匹配
- Therapist/Output: 返回最左侧的 strict 匹配
- Notes: 顺序优先

### Example 3

- Client/Input: 所有成员均验证失败
- Therapist/Output: 返回全部错误
- Notes: 汇总错误

## Triggers

- 需要可预测的按顺序优先的 Union 解析
- Union 成员为标量或简单类型
- 希望精确类型匹配时立即短路返回

## Examples

### Example 1

Input:

  Union[int, str] 输入精确匹配 int 的值

Output:

  立即返回 int 成员，不再尝试 str

Notes:

  精确类型匹配短路

### Example 2

Input:

  无精确匹配但存在多个 strict 匹配

Output:

  返回最左侧的 strict 匹配

Notes:

  顺序优先

### Example 3

Input:

  所有成员均验证失败

Output:

  返回全部错误

Notes:

  汇总错误
