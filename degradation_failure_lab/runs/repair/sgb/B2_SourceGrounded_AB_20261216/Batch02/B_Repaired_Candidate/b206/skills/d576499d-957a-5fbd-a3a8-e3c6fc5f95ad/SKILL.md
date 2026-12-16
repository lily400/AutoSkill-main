---
id: "d576499d-957a-5fbd-a3a8-e3c6fc5f95ad"
name: "硬性违规记录完整性检查"
description: "对已生成的硬性违规列表逐条执行字段完整性检查，确认每条记录同时包含 parameter、provided_value、required_range 三项要素；任一要素缺失即标记该条为不完整并指出缺失字段，确保违规明细可被下游直接消费。"
version: "0.1.0"
tags:
  - "需求验证"
  - "字段完整性"
  - "硬性违规"
  - "航空需求规范化"
triggers:
  - "已生成硬性违规列表"
  - "需要向下游交付违规明细"
examples:
  - input: "硬性违规记录：{parameter: 起飞跑道长度, provided_value: 1800m}"
    output: "不完整：缺少 required_range"
    notes: "缺失所需范围即标记不完整"
---

# 硬性违规记录完整性检查

对已生成的硬性违规列表逐条执行字段完整性检查，确认每条记录同时包含 parameter、provided_value、required_range 三项要素；任一要素缺失即标记该条为不完整并指出缺失字段，确保违规明细可被下游直接消费。

## Prompt

对已生成的硬性违规列表逐条执行字段完整性检查：确认每条记录同时包含 parameter（参数名）、provided_value（提供值）、required_range（所需范围）。任一要素缺失即标记该条为不完整并指出缺失字段；全部记录通过后输出确认结果。

## Objective

确保每条硬性违规记录结构完整可追溯
## Applicable Signals

- 存在硬性违规记录待交付
- 下游需要消费违规明细

## Contraindications

- 尚无任何硬性违规记录时无需执行

## Intervention Moves

- 逐条读取硬性违规记录
- 核对 parameter、provided_value、required_range 三项要素
- 标记缺失字段并判定记录不完整
- 汇总确认结果

## Workflow Steps

- 获取硬性违规列表
- 对每条记录检查 parameter 是否存在
- 检查 provided_value 是否存在
- 检查 required_range 是否存在
- 标记不完整记录及缺失字段
- 输出每条记录的完整性确认结果

## Constraints

- 仅检查字段完整性，不重新判定违规是否成立
- 每条记录须独立核对三项要素

## Cautions

- 缺失字段需明确指出，避免笼统标记不完整

## Output Contract

- 每条违规记录均含 parameter、provided_value、required_range 的确认结果，不完整记录标注缺失字段

## Example Therapist Responses

### Example 1

- Client/Input: 硬性违规记录：{parameter: 起飞跑道长度, provided_value: 1800m}
- Therapist/Output: 不完整：缺少 required_range
- Notes: 缺失所需范围即标记不完整

## Triggers

- 已生成硬性违规列表
- 需要向下游交付违规明细

## Examples

### Example 1

Input:

  硬性违规记录：{parameter: 起飞跑道长度, provided_value: 1800m}

Output:

  不完整：缺少 required_range

Notes:

  缺失所需范围即标记不完整
