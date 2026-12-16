---
id: "1229c8c2-4c1c-53e3-bca2-898d54fef1e3"
name: "数值稳定性警示标注"
description: "当数值稳定性为假或不确定性高时，在风险输出中附加明确的稳定性警示语句，避免过度自信结论；保留上游数值原样。"
version: "0.1.0"
tags:
  - "不确定性沟通"
  - "警示标注"
  - "数值稳定性"
  - "风险输出修订"
triggers:
  - "输出中包含 numerical_stability 字段且为 false"
  - "不确定性状态标记为高"
  - "任务要求包含适当的稳定性警示"
examples:
  - input: "numerical_stability: false；不确定性状态：高"
    output: "稳定性警示：本次模拟数值稳定性为假且不确定性高，相关概率结论仅供参考，不应视为确定性判断。"
    notes: "保留上游数值不变"
---

# 数值稳定性警示标注

当数值稳定性为假或不确定性高时，在风险输出中附加明确的稳定性警示语句，避免过度自信结论；保留上游数值原样。

## Prompt

在生成或修订风险输出时，先检查数值稳定性标志与不确定性状态。若 numerical_stability 为 false 或不确定性状态为高，则在输出中加入明确的稳定性警示语句，说明结论受数值不稳定或高不确定性影响，不应作为确定性判断。保留上游数值原样，不修改概率、区间或敏感性数值。

## Objective

在风险输出中附加恰当的数值稳定性警示
## Applicable Signals

- numerical_stability 为 false
- 不确定性状态为高
- 存在高不确定性区间或方差指标

## Contraindications

- 数值稳定且不确定性低时无需附加稳定性警示

## Intervention Moves

- 检查数值稳定性标志与不确定性状态
- 在输出中插入明确的稳定性警示语句
- 保留上游数值原样不改动

## Workflow Steps

- 读取数值稳定性标志与不确定性状态
- 判断是否满足警示条件（numerical_stability 为 false 或不确定性为高）
- 若满足，在输出中写入明确的稳定性警示语句
- 核对上游数值未被修改

## Constraints

- 不得修改上游概率、区间、方差等数值
- 警示语句须明确指向数值不稳定或高不确定性
- 仅在满足触发条件时附加警示

## Cautions

- 避免将警示表述为确定性结论
- 警示不应替代可行性约束与违规代码的说明

## Output Contract

- 输出中包含明确的稳定性警示语句，且上游数值保持原样。

## Example Therapist Responses

### Example 1

- Client/Input: numerical_stability: false；不确定性状态：高
- Therapist/Output: 稳定性警示：本次模拟数值稳定性为假且不确定性高，相关概率结论仅供参考，不应视为确定性判断。
- Notes: 保留上游数值不变

## Triggers

- 输出中包含 numerical_stability 字段且为 false
- 不确定性状态标记为高
- 任务要求包含适当的稳定性警示

## Examples

### Example 1

Input:

  numerical_stability: false；不确定性状态：高

Output:

  稳定性警示：本次模拟数值稳定性为假且不确定性高，相关概率结论仅供参考，不应视为确定性判断。

Notes:

  保留上游数值不变
