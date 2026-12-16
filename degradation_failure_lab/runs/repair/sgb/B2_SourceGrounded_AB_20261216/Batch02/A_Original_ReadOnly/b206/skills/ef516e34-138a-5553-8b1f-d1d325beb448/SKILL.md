---
id: "ef516e34-138a-5553-8b1f-d1d325beb448"
name: "硬/软约束违规判定"
description: "对已解析并完成单位归一化的单条航空运行需求，依据硬约束与软约束定义判定其是否违规，并输出带具体违规说明的状态标记（HARD_FAIL 或 SOFT_WARNING）。用于需求校验阶段需要给出通过/失败结论时。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "约束校验"
  - "规则判定"
  - "可行性校验"
triggers:
  - "需求已解析并完成单位归一化"
  - "需要判定某条需求是否满足硬/软约束"
  - "需要给出通过/失败结论"
examples:
  - input: "某条已归一化需求违反硬约束"
    output: "status = HARD_FAIL，并记录具体违规内容"
    notes: "硬约束违规"
  - input: "某条已归一化需求违反软约束"
    output: "status = SOFT_WARNING，并给出解释"
    notes: "软约束违规"
---

# 硬/软约束违规判定

对已解析并完成单位归一化的单条航空运行需求，依据硬约束与软约束定义判定其是否违规，并输出带具体违规说明的状态标记（HARD_FAIL 或 SOFT_WARNING）。用于需求校验阶段需要给出通过/失败结论时。

## Prompt

针对单条已解析且单位已归一化的需求，逐条比对硬约束与软约束定义：若违反硬约束，标记 status = HARD_FAIL 并记录具体违规内容；若违反软约束，标记 status = SOFT_WARNING 并给出解释。仅做单条约束判定，不承担整体可行性校验或安全标记流程。

## Objective

对每条需求给出 HARD_FAIL 或 SOFT_WARNING 状态并记录具体违规内容
## Applicable Signals

- 需求已解析并完成单位归一化
- 存在可用的硬约束与软约束定义
- 需要判定某条需求是否满足硬/软约束

## Contraindications

- 需求尚未解析或单位未归一化
- 缺少约束定义无法判定

## Intervention Moves

- 比对硬约束定义，判定是否违反
- 违反硬约束时标记 HARD_FAIL 并记录具体违规
- 比对软约束定义，判定是否违反
- 违反软约束时标记 SOFT_WARNING 并给出解释

## Workflow Steps

- 确认需求已解析且单位已归一化
- 逐条比对硬约束定义
- 若违反硬约束，标记 status = HARD_FAIL 并记录具体违规内容
- 逐条比对软约束定义
- 若违反软约束，标记 status = SOFT_WARNING 并给出解释

## Constraints

- 仅对单条需求做约束判定，不扩展到整体可行性校验或安全标记流程
- 判定必须基于已定义的硬约束与软约束
- 状态标记必须附带具体违规说明

## Cautions

- 需求未解析或单位未归一化时不得判定
- 缺少约束定义时不得臆断结论

## Output Contract

- 每条需求附带 HARD_FAIL 或 SOFT_WARNING 状态及具体违规说明的校验结果

## Example Therapist Responses

### Example 1

- Client/Input: 某条已归一化需求违反硬约束
- Therapist/Output: status = HARD_FAIL，并记录具体违规内容
- Notes: 硬约束违规

### Example 2

- Client/Input: 某条已归一化需求违反软约束
- Therapist/Output: status = SOFT_WARNING，并给出解释
- Notes: 软约束违规

## Triggers

- 需求已解析并完成单位归一化
- 需要判定某条需求是否满足硬/软约束
- 需要给出通过/失败结论

## Examples

### Example 1

Input:

  某条已归一化需求违反硬约束

Output:

  status = HARD_FAIL，并记录具体违规内容

Notes:

  硬约束违规

### Example 2

Input:

  某条已归一化需求违反软约束

Output:

  status = SOFT_WARNING，并给出解释

Notes:

  软约束违规
