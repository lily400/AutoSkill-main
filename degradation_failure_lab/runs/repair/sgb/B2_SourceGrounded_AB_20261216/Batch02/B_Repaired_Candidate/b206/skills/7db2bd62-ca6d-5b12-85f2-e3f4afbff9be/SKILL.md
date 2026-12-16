---
id: "7db2bd62-ca6d-5b12-85f2-e3f4afbff9be"
name: "关键参数缺失硬失败与澄清问题生成"
description: "在进入需求校验前检查关键参数（PPAX、required_range、runway_length.primary、budget_usd）是否缺失；若缺失则标记 HARD_FAIL 并生成澄清问题，禁止继续校验。用于输入验收与解析阶段的门控。"
version: "0.1.0"
tags:
  - "需求完整性校验"
  - "硬性门控"
  - "澄清问题"
  - "航空需求规范化"
triggers:
  - "准备进入需求校验阶段"
  - "输入需求包可能缺少关键参数"
  - "需要判断是否可继续校验"
examples:
  - input: "需求包缺少 budget_usd，其余关键参数齐备"
    output: "status = HARD_FAIL；澄清问题：请问您的预算金额及支付币种是多少？"
    notes: "关键参数缺失即阻断校验"
  - input: "关键参数齐备，仅缺少非关键参数"
    output: "非关键参数取 \"flexible\"，继续校验。"
    notes: "非关键缺失不触发硬失败"
---

# 关键参数缺失硬失败与澄清问题生成

在进入需求校验前检查关键参数（PPAX、required_range、runway_length.primary、budget_usd）是否缺失；若缺失则标记 HARD_FAIL 并生成澄清问题，禁止继续校验。用于输入验收与解析阶段的门控。

## Prompt

在开始需求校验前，先核对关键参数 PPAX、required_range、runway_length.primary、budget_usd 是否齐备。若任一缺失：将状态置为 HARD_FAIL，针对每个缺失项生成澄清问题，并停止后续校验流程。若仅缺少非关键参数：以 "flexible" 作为默认值，继续校验。

## Objective

阻止在关键参数缺失时继续校验，并输出澄清问题清单
## Applicable Signals

- 输入需求包待校验
- 关键参数可能未提供
- 需要决定是否放行进入校验

## Contraindications

- 仅缺少非关键参数时不应触发硬失败
- 关键参数已确认齐备并已进入后续校验时不再适用

## Intervention Moves

- 逐项核对 PPAX、required_range、runway_length.primary、budget_usd
- 对缺失关键参数标记 HARD_FAIL
- 为每个缺失关键参数生成澄清问题
- 对缺失非关键参数使用 "flexible" 默认值并继续

## Workflow Steps

- 检查 PPAX、required_range、runway_length.primary、budget_usd 是否存在
- 若存在缺失关键参数：置状态为 HARD_FAIL，生成对应澄清问题，停止校验
- 若无关键参数缺失：对缺失的非关键参数填 "flexible"，继续校验

## Constraints

- 关键参数缺失时不得继续校验
- 澄清问题须覆盖每个缺失的关键参数
- 非关键参数缺失只能以 "flexible" 默认处理

## Cautions

- 不要将非关键参数缺失误判为硬失败
- HARD_FAIL 时停止后续验证，保留硬失败状态和澄清问题

## Output Contract

- 状态为 HARD_FAIL 并附缺失关键参数的澄清问题列表；若无关键参数缺失则放行进入校验。

## Example Therapist Responses

### Example 1

- Client/Input: 需求包缺少 budget_usd，其余关键参数齐备
- Therapist/Output: status = HARD_FAIL；澄清问题：请问您的预算金额及支付币种是多少？
- Notes: 关键参数缺失即阻断校验

### Example 2

- Client/Input: 关键参数齐备，仅缺少非关键参数
- Therapist/Output: 非关键参数取 "flexible"，继续校验。
- Notes: 非关键缺失不触发硬失败

## Triggers

- 准备进入需求校验阶段
- 输入需求包可能缺少关键参数
- 需要判断是否可继续校验

## Examples

### Example 1

Input:

  需求包缺少 budget_usd，其余关键参数齐备

Output:

  status = HARD_FAIL；澄清问题：请问您的预算金额及支付币种是多少？

Notes:

  关键参数缺失即阻断校验

### Example 2

Input:

  关键参数齐备，仅缺少非关键参数

Output:

  非关键参数取 "flexible"，继续校验。

Notes:

  非关键缺失不触发硬失败
