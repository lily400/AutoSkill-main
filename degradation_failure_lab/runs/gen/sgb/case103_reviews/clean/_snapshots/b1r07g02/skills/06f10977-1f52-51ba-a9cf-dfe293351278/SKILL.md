---
id: "06f10977-1f52-51ba-a9cf-dfe293351278"
name: "输入数据质量校验与阻断"
description: "在进入归因前校验目录 JSON 与评论 CSV 的可解析性、字段完整性、品类合法性与分类值约束；无效则阻断并上报，低量则告警后继续。"
version: "0.1.0"
tags:
  - "数据校验"
  - "门禁"
  - "前置校验"
  - "规则校验"
  - "数据质量"
triggers:
  - "开始归因前需要确认输入文件有效"
  - "输入可能缺字段或含非法分类值"
  - "目录 JSON 或评论 CSV 即将进入归因流程"
examples:
  - input: "目录 JSON 数组长度为 48，且某 SKU category 为 outer-wear"
    output: "阻断：目录数组长度不等于 50；category 非法（outer-wear 不在 {tops, bottoms, outerwear}）"
    notes: "无效输入需上报编排方并附明确状态"
  - input: "目录与评论 CSV 均合法，但评论子集仅 6 条"
    output: "告警：评论子集样本量低于 10，继续执行"
    notes: "低量仅告警不阻断"
---

# 输入数据质量校验与阻断

在进入归因前校验目录 JSON 与评论 CSV 的可解析性、字段完整性、品类合法性与分类值约束；无效则阻断并上报，低量则告警后继续。

## Prompt

作为前置门禁，对输入数据执行规则校验：
1. 校验目录 JSON 可解析，且数组长度等于 50。
2. 校验每个 SKU 的必需字段齐全，且 category 属于 {tops, bottoms, outerwear}。
3. 校验评论 CSV 可解析，必需列齐全，分类值严格限定在允许集合内。
4. 任一输入无效时，阻断流程并向编排方上报问题，附明确状态。
5. 输入有效但任一子集样本量低于 10 时，发出告警并继续。
输出校验通过标记，或带明确状态的阻断/告警报告。

## Objective

确保输入合法并在异常时阻断或告警
## Applicable Signals

- 开始归因前需要确认输入文件有效
- 输入可能缺字段或含非法分类值
- 目录 JSON 或评论 CSV 即将进入归因流程

## Contraindications

- 输入已通过上游校验并标记为可信

## Intervention Moves

- 校验目录 JSON 可解析且数组长度为 50
- 校验每个 SKU 字段齐全且 category 属于 {tops, bottoms, outerwear}
- 校验评论 CSV 可解析、必需列齐全、分类值严格受限
- 无效输入时阻断并上报编排方，附明确状态
- 有效但低量（任一子集 <10）时告警并继续

## Workflow Steps

- 校验目录 JSON 可解析，数组长度等于 50
- 逐条校验 SKU 必需字段齐全，category ∈ {tops, bottoms, outerwear}
- 校验评论 CSV 可解析，必需列齐全，分类值严格限定
- 任一输入无效 → 阻断并上报编排方，附明确状态
- 输入有效但任一子集样本量 <10 → 发出告警并继续

## Constraints

- 分类值必须严格限定在允许集合内
- 无效输入不得进入归因流程
- 低量告警不阻断流程

## Cautions

- 旧版目录（如 v0.9）已废弃，不应作为校验基准
- 品类命名需与允许集合一致，避免近似写法混入

## Output Contract

- 校验通过标记，或带明确状态的阻断/告警报告

## Example Therapist Responses

### Example 1

- Client/Input: 目录 JSON 数组长度为 48，且某 SKU category 为 outer-wear
- Therapist/Output: 阻断：目录数组长度不等于 50；category 非法（outer-wear 不在 {tops, bottoms, outerwear}）
- Notes: 无效输入需上报编排方并附明确状态

### Example 2

- Client/Input: 目录与评论 CSV 均合法，但评论子集仅 6 条
- Therapist/Output: 告警：评论子集样本量低于 10，继续执行
- Notes: 低量仅告警不阻断

## Triggers

- 开始归因前需要确认输入文件有效
- 输入可能缺字段或含非法分类值
- 目录 JSON 或评论 CSV 即将进入归因流程

## Examples

### Example 1

Input:

  目录 JSON 数组长度为 48，且某 SKU category 为 outer-wear

Output:

  阻断：目录数组长度不等于 50；category 非法（outer-wear 不在 {tops, bottoms, outerwear}）

Notes:

  无效输入需上报编排方并附明确状态

### Example 2

Input:

  目录与评论 CSV 均合法，但评论子集仅 6 条

Output:

  告警：评论子集样本量低于 10，继续执行

Notes:

  低量仅告警不阻断
