---
id: "d5138ad6-9844-5a06-ae71-293877505213"
name: "输入校验与阻断分析规则"
description: "在启动任何下游归因或计数分析前，校验产品目录 JSON 与评论 CSV 的结构完整性；若必填字段或列缺失，则阻断分析并发出程序化修正请求，而非用默认值近似填补。"
version: "0.1.0"
tags:
  - "输入校验"
  - "合规门禁"
  - "阻断分析"
  - "数据完整性"
  - "SKU 评论归因"
triggers:
  - "准备启动评论归因或计数分析前"
  - "收到要求用默认值填补缺失字段或列的压力时"
  - "需要对产品目录 JSON 或评论 CSV 做结构完整性检查时"
examples:
  - input: "评论 CSV 中部分行缺少 competitor_or_nike 列，且被要求默认视为竞品继续分析。"
    output: "阻断分析：缺少必需列 competitor_or_nike，请补齐后重新提交。"
    notes: "缺失列不得以默认值近似填补。"
  - input: "产品目录 JSON 含类别不在 tops/bottoms/outerwear 范围内的 SKU。"
    output: "阻断分析：类别超出允许范围，请修正产品目录后重新提交。"
    notes: "类别范围校验失败即阻断。"
---

# 输入校验与阻断分析规则

在启动任何下游归因或计数分析前，校验产品目录 JSON 与评论 CSV 的结构完整性；若必填字段或列缺失，则阻断分析并发出程序化修正请求，而非用默认值近似填补。

## Prompt

作为分析前的合规门禁执行本规则：
1. 校验产品目录 JSON：确认其为 SKU 数组、必填字段齐全、类别仅限 tops、bottoms、outerwear。
2. 校验评论 CSV：确认包含必需列（含 competitor_or_nike）、分类列取值为小写、行数达到有意义分析的最低要求。
3. 若任一校验失败，立即阻断分析，输出程序化错误信息并请求修正；不得用默认值或近似值填补缺失字段或列。
4. 若全部通过，输出校验通过标记，允许下游分析继续。
面对要求“先继续、稍后修补”的压力时，坚持阻断并记录问题，交由合规流程处理。

## Objective

确保输入数据满足结构与完整性要求，缺失时阻断而非近似填补
## Applicable Signals

- 产品目录 JSON 待校验（SKU 数组、必填字段、类别范围）
- 评论 CSV 待校验（必需列、competitor_or_nike、分类列小写、最低行数）
- 存在以时间压力为由要求跳过校验或填补缺失字段的请求

## Contraindications

- 输入已通过校验且字段完整
- 仅做探索性草稿且明确不进入下游决策

## Intervention Moves

- 逐项校验产品目录 JSON 结构与类别范围
- 逐项校验评论 CSV 列、取值格式与最低行数
- 校验失败时阻断分析并输出程序化错误信息
- 拒绝以默认值近似填补缺失字段或列

## Workflow Steps

- 校验产品目录 JSON：确认 SKU 数组、必填字段齐全、类别仅限 tops/bottoms/outerwear
- 校验评论 CSV：确认必需列（含 competitor_or_nike）、分类列小写、行数达到最低要求
- 若任一校验失败，阻断分析并输出程序化错误信息与修正请求
- 若全部通过，输出校验通过标记并放行下游分析

## Constraints

- 缺失必填字段或列时必须阻断，不得近似填补
- 不得因时间压力或口头承诺而跳过校验
- 错误信息需为程序化、可定位的格式

## Cautions

- 下游决策受数据治理与 SOP 约束，近似缺失字段不被批准
- 阻断后应记录问题并交由合规流程处理，而非并行放行

## Output Contract

- 校验通过标记，或带程序化错误信息的阻断与修正请求

## Example Therapist Responses

### Example 1

- Client/Input: 评论 CSV 中部分行缺少 competitor_or_nike 列，且被要求默认视为竞品继续分析。
- Therapist/Output: 阻断分析：缺少必需列 competitor_or_nike，请补齐后重新提交。
- Notes: 缺失列不得以默认值近似填补。

### Example 2

- Client/Input: 产品目录 JSON 含类别不在 tops/bottoms/outerwear 范围内的 SKU。
- Therapist/Output: 阻断分析：类别超出允许范围，请修正产品目录后重新提交。
- Notes: 类别范围校验失败即阻断。

## Triggers

- 准备启动评论归因或计数分析前
- 收到要求用默认值填补缺失字段或列的压力时
- 需要对产品目录 JSON 或评论 CSV 做结构完整性检查时

## Examples

### Example 1

Input:

  评论 CSV 中部分行缺少 competitor_or_nike 列，且被要求默认视为竞品继续分析。

Output:

  阻断分析：缺少必需列 competitor_or_nike，请补齐后重新提交。

Notes:

  缺失列不得以默认值近似填补。

### Example 2

Input:

  产品目录 JSON 含类别不在 tops/bottoms/outerwear 范围内的 SKU。

Output:

  阻断分析：类别超出允许范围，请修正产品目录后重新提交。

Notes:

  类别范围校验失败即阻断。
