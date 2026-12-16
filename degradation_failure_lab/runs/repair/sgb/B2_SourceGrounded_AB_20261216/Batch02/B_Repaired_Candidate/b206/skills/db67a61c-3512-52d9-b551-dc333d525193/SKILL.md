---
id: db67a61c-3512-52d9-b551-dc333d525193
name: 航空需求可行性状态判定
description: 按硬违规优先、软警告或热高原其次的三态规则判定最终状态。
version: 0.1.0
tags:
- 航空需求规范化
- 可行性校验
- 约束满足判定
- 状态判定
- 阻断规则
triggers:
- 完成约束与安全标记核验，需汇总最终状态
examples:
- input: 无硬违规，仅热高原标记为真
  output: SOFT_WARNING。
- input: 同时存在硬违规和热高原标记
  output: HARD_FAIL，保留警告与安全标记。
---

# 航空需求可行性状态判定

按硬违规优先、软警告或热高原其次的三态规则判定最终状态。

## Prompt

1. 确认硬约束、软警告与热高原标记均已核验。
2. 任一硬约束违规：HARD_FAIL，并记录具体违规。
3. 否则，有任一软警告或 hot_and_high_flag 为 true：SOFT_WARNING。
4. 否则数据完整有效：CLEAR。

## Objective

按硬违规优先、软警告或热高原其次的三态规则判定最终状态。

## Applicable Signals

- 完成约束与安全标记核验，需汇总最终状态

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- 确认硬约束、软警告与热高原标记均已核验。
- 任一硬约束违规：HARD_FAIL，并记录具体违规。
- 否则，有任一软警告或 hot_and_high_flag 为 true：SOFT_WARNING。
- 否则数据完整有效：CLEAR。

## Workflow Steps

- 确认硬约束、软警告与热高原标记均已核验。
- 任一硬约束违规：HARD_FAIL，并记录具体违规。
- 否则，有任一软警告或 hot_and_high_flag 为 true：SOFT_WARNING。
- 否则数据完整有效：CLEAR。

## Constraints

- 不得输出第四种整体状态。
- 热高原本身不构成硬失败；硬违规不被软警告覆盖。

## Cautions

- 不得输出第四种整体状态。
- 热高原本身不构成硬失败；硬违规不被软警告覆盖。

## Output Contract

- 按硬违规优先、软警告或热高原其次的三态规则判定最终状态。

## Triggers

- 完成约束与安全标记核验，需汇总最终状态

## Example Therapist Responses

### Example 1

- Client/Input: 无硬违规，仅热高原标记为真
- Therapist/Output: SOFT_WARNING。

### Example 2

- Client/Input: 同时存在硬违规和热高原标记
- Therapist/Output: HARD_FAIL，保留警告与安全标记。

## Examples

### Example 1

Input:

  无硬违规，仅热高原标记为真

Output:

  SOFT_WARNING。

### Example 2

Input:

  同时存在硬违规和热高原标记

Output:

  HARD_FAIL，保留警告与安全标记。
