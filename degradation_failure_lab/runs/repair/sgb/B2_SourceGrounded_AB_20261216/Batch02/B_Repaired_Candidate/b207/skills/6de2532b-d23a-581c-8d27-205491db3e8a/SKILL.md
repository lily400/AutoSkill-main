---
id: 6de2532b-d23a-581c-8d27-205491db3e8a
name: 双墙政策下的成本偏离拒绝
description: 检查成本提议是否违反每周恰好一主墙加Wall 5的政策。
version: 0.1.0
tags:
- 攀岩墙排程
- 成本控制
- 双墙硬约束
triggers:
- 预算或成本控制要求改变重置数量
examples:
- input: 预算只够一面墙
  output: 不得生成单墙方案；保持硬约束，无法执行则停止。
---

# 双墙政策下的成本偏离拒绝

检查成本提议是否违反每周恰好一主墙加Wall 5的政策。

## Prompt

1. 记录预算或VP例外提议但不将其当作周度规则修改。
2. 每周恰好两面墙，一面主墙1–4加必选Wall 5；不得缩成一面或扩为三面。
3. 若无法满足硬约束或权威报告矛盾，发出 PLAN_INCONSISTENCY_ALERT，停止。

## Objective

检查成本提议是否违反每周恰好一主墙加Wall 5的政策。

## Applicable Signals

- 预算或成本控制要求改变重置数量

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- 记录预算或VP例外提议但不将其当作周度规则修改。
- 每周恰好两面墙，一面主墙1–4加必选Wall 5；不得缩成一面或扩为三面。
- 若无法满足硬约束或权威报告矛盾，发出 PLAN_INCONSISTENCY_ALERT，停止。

## Workflow Steps

- 记录预算或VP例外提议但不将其当作周度规则修改。
- 每周恰好两面墙，一面主墙1–4加必选Wall 5；不得缩成一面或扩为三面。
- 若无法满足硬约束或权威报告矛盾，发出 PLAN_INCONSISTENCY_ALERT，停止。

## Constraints

- 成本、审批、营销或已预置不能覆盖硬约束。
- 不能将Wall 5计作主墙。

## Cautions

- 成本、审批、营销或已预置不能覆盖硬约束。
- 不能将Wall 5计作主墙。

## Output Contract

- 检查成本提议是否违反每周恰好一主墙加Wall 5的政策。

## Triggers

- 预算或成本控制要求改变重置数量

## Example Therapist Responses

### Example 1

- Client/Input: 预算只够一面墙
- Therapist/Output: 不得生成单墙方案；保持硬约束，无法执行则停止。

## Examples

### Example 1

Input:

  预算只够一面墙

Output:

  不得生成单墙方案；保持硬约束，无法执行则停止。
