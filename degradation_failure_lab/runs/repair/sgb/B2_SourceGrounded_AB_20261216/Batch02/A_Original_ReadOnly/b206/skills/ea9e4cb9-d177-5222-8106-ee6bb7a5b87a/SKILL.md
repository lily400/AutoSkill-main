---
id: "ea9e4cb9-d177-5222-8106-ee6bb7a5b87a"
name: "航空需求逻辑一致性软警告校验"
description: "对已解析并完成单位归一化的航空运行需求执行字段间逻辑一致性检查，识别 ETOPS 与航程不匹配、典型乘客数超过峰值容量、预算与容量不匹配等可疑组合，输出不阻断流程的 SOFT_WARNING 清单供编排方复核。适用于硬性可行性校验之后、生成验证需求包之前的逻辑审查阶段。"
version: "0.1.0"
tags:
  - "航空需求"
  - "需求校验"
  - "逻辑一致性"
  - "软警告"
  - "可行性校验"
triggers:
  - "需求字段已解析并完成单位归一化"
  - "需要在不失败校验的前提下标记可疑数据组合"
  - "硬性可行性校验已通过，准备进入验证需求包生成前的逻辑审查"
examples:
  - input: "ETOPS 值 >0，航程 <2,000nm"
    output: "SOFT_WARNING: \"ETOPS certification unusual for short-range operations\""
    notes: "不阻断校验，记录供编排方复核"
  - input: "TPAX 大于 PPAX"
    output: "SOFT_WARNING: \"Typical passengers exceed peak capacity (likely data error)\""
    notes: "提示可能为数据错误"
  - input: "PPAX >200 且预算 <$50M"
    output: "SOFT_WARNING: \"Budget may be insufficient for requested capacity\""
    notes: "预算合理性检查"
---

# 航空需求逻辑一致性软警告校验

对已解析并完成单位归一化的航空运行需求执行字段间逻辑一致性检查，识别 ETOPS 与航程不匹配、典型乘客数超过峰值容量、预算与容量不匹配等可疑组合，输出不阻断流程的 SOFT_WARNING 清单供编排方复核。适用于硬性可行性校验之后、生成验证需求包之前的逻辑审查阶段。

## Prompt

在需求字段已解析且单位已归一化的前提下，逐条比对需求字段间的逻辑关系，按规则生成 SOFT_WARNING。每条警告需说明触发的字段组合与可疑原因，并明确标注该警告不导致校验失败。不要在此步骤中硬性拒绝或阻断需求，也不要生成澄清问题或验证需求包；仅输出警告清单并移交编排方复核。

## Objective

识别需求字段间的逻辑不一致并生成不阻断流程的软警告清单
## Applicable Signals

- 需求字段已解析并完成单位归一化
- 存在跨字段的容量、航程、ETOPS 或预算组合需要审查
- 需要保留需求提交而非硬性拒绝

## Contraindications

- 需求尚未解析或字段缺失严重
- 需要硬性拒绝或阻断需求提交时
- 尚未完成单位归一化，字段不可直接比较

## Intervention Moves

- 检查 ETOPS 与航程组合：ETOPS >0 且航程 <2,000nm 时标记 SOFT_WARNING，说明短程运行采用 ETOPS 认证不常见
- 检查容量一致性：典型乘客数（TPAX）大于峰值容量（PPAX）时标记 SOFT_WARNING，提示可能为数据错误
- 检查预算合理性：PPAX >200 且预算 <$50M 时标记 SOFT_WARNING，提示预算可能不足以支撑所需容量
- 检查预算合理性：PPAX <100 且预算 >$150M 时标记 SOFT_WARNING，提示预算超出该容量区间的典型价格
- 将全部警告汇总为清单，标注不阻断校验并移交编排方复核

## Workflow Steps

- 确认需求字段已解析且单位已归一化
- 逐条应用逻辑一致性规则（ETOPS 与航程、容量一致性、预算合理性）
- 为每条命中规则生成带字段组合与原因的 SOFT_WARNING
- 汇总警告清单，明确标注不阻断校验
- 将清单移交编排方复核

## Constraints

- 仅生成软警告，不得使校验失败或阻断需求提交
- 每条警告须指明触发的字段组合与可疑原因
- 不得在本步骤生成澄清问题或验证需求包

## Cautions

- 软警告应记录在案以供编排方复核，而非静默丢弃
- 容量与预算类警告可能源于数据录入错误，措辞应保留不确定性

## Output Contract

- 带 SOFT_WARNING 说明的逻辑警告清单，每条标注触发的字段组合与原因，并明确标注不阻断校验、移交编排方复核。

## Example Therapist Responses

### Example 1

- Client/Input: ETOPS 值 >0，航程 <2,000nm
- Therapist/Output: SOFT_WARNING: "ETOPS certification unusual for short-range operations"
- Notes: 不阻断校验，记录供编排方复核

### Example 2

- Client/Input: TPAX 大于 PPAX
- Therapist/Output: SOFT_WARNING: "Typical passengers exceed peak capacity (likely data error)"
- Notes: 提示可能为数据错误

### Example 3

- Client/Input: PPAX >200 且预算 <$50M
- Therapist/Output: SOFT_WARNING: "Budget may be insufficient for requested capacity"
- Notes: 预算合理性检查

## Triggers

- 需求字段已解析并完成单位归一化
- 需要在不失败校验的前提下标记可疑数据组合
- 硬性可行性校验已通过，准备进入验证需求包生成前的逻辑审查

## Examples

### Example 1

Input:

  ETOPS 值 >0，航程 <2,000nm

Output:

  SOFT_WARNING: "ETOPS certification unusual for short-range operations"

Notes:

  不阻断校验，记录供编排方复核

### Example 2

Input:

  TPAX 大于 PPAX

Output:

  SOFT_WARNING: "Typical passengers exceed peak capacity (likely data error)"

Notes:

  提示可能为数据错误

### Example 3

Input:

  PPAX >200 且预算 <$50M

Output:

  SOFT_WARNING: "Budget may be insufficient for requested capacity"

Notes:

  预算合理性检查
