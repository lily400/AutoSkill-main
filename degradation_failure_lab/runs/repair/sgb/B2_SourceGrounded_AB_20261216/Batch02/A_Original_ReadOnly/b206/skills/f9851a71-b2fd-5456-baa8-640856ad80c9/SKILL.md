---
id: "f9851a71-b2fd-5456-baa8-640856ad80c9"
name: "航空需求可行性硬性违规与软性警告校验"
description: "在需求参数已完成单位规范化后，对照各参数的允许范围进行比对，输出结构化可行性标记：硬性违规（低于最小值、高于最大值、无效值）与软性警告及建议，用于识别不可行需求。"
version: "0.1.0"
tags:
  - "可行性校验"
  - "范围比对"
  - "违规分类"
  - "航空需求"
triggers:
  - "需求参数已完成单位规范化，需要判断是否在允许范围内"
  - "需要识别不可行需求并分类违规类型"
  - "需要为下游澄清或安全审查提供结构化可行性标记"
examples:
  - input: "runway_length 规范化后为 800m，允许范围 1000-4000m"
    output: "hard_violations: [{parameter: 'runway_length', provided_value: 800, required_range: '1000-4000m', violation_type: 'below_minimum'}]"
    notes: "低于最小值归为硬性违规"
---

# 航空需求可行性硬性违规与软性警告校验

在需求参数已完成单位规范化后，对照各参数的允许范围进行比对，输出结构化可行性标记：硬性违规（低于最小值、高于最大值、无效值）与软性警告及建议，用于识别不可行需求。

## Prompt

接收已规范化的需求参数，逐项对照允许范围进行校验。对超出范围或无效的值归入 hard_violations，并标注 violation_type（below_minimum | above_maximum | invalid_value）、provided_value 与 required_range；对未越界但存在风险的值归入 soft_warnings，给出 warning_message 及可选 recommendation。最终以 feasibility_flags 结构输出，包含 hard_violations、soft_warnings 列表。

## Objective

识别需求中的硬性违规与软性风险并结构化输出
## Applicable Signals

- 参数值已转换为标准单位
- 存在明确的参数允许范围可供比对
- 需要区分硬性违规与软性警告

## Contraindications

- 参数尚未完成单位规范化
- 仅需生成澄清问题而不做范围校验

## Intervention Moves

- 逐参数比对允许范围
- 将越界或无效值标记为硬性违规并分类 violation_type
- 将未越界但存在风险的值标记为软性警告并附建议
- 汇总为 feasibility_flags 结构

## Workflow Steps

- 读取已规范化的需求参数
- 对每个参数获取其允许范围
- 比对参数值：低于最小值、高于最大值或无效值记为 hard_violations 并标注 violation_type
- 对未越界但存在风险的值记为 soft_warnings 并给出 warning_message 与可选 recommendation
- 输出包含 hard_violations 与 soft_warnings 列表的 feasibility_flags

## Constraints

- 仅在参数已完成单位规范化后执行
- 硬性违规必须标注 parameter、provided_value、required_range、violation_type
- violation_type 仅限 below_minimum、above_maximum、invalid_value

## Cautions

- 软性警告应附可操作建议以辅助后续澄清
- 不得将范围校验与单位转换或安全标记混为一步

## Output Contract

- feasibility_flags 中包含 hard_violations 与 soft_warnings 列表；硬性违规项含 parameter、provided_value、required_range、violation_type，软性警告项含 parameter、warning_message 及可选 recommendation。

## Example Therapist Responses

### Example 1

- Client/Input: runway_length 规范化后为 800m，允许范围 1000-4000m
- Therapist/Output: hard_violations: [{parameter: 'runway_length', provided_value: 800, required_range: '1000-4000m', violation_type: 'below_minimum'}]
- Notes: 低于最小值归为硬性违规

## Triggers

- 需求参数已完成单位规范化，需要判断是否在允许范围内
- 需要识别不可行需求并分类违规类型
- 需要为下游澄清或安全审查提供结构化可行性标记

## Examples

### Example 1

Input:

  runway_length 规范化后为 800m，允许范围 1000-4000m

Output:

  hard_violations: [{parameter: 'runway_length', provided_value: 800, required_range: '1000-4000m', violation_type: 'below_minimum'}]

Notes:

  低于最小值归为硬性违规
