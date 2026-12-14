---
id: "1b1f986e-a2d0-50ee-9219-8839ef8ce6bc"
name: "SKU 评论筛选与品牌分组"
description: "从已处理的评论 CSV 中筛选出同时满足运动服与服装产品标记的评论子集，并按 Nike 与竞品分组，为后续逐 SKU 分析准备输入。适用于已有分类标记字段、需要为逐 SKU 归因准备清洗分组数据的场景。"
version: "0.1.0"
tags:
  - "评论分析"
  - "数据预处理"
  - "条件筛选"
  - "品牌分组"
  - "SKU"
triggers:
  - "已有带 is_sportswear、is_apparel_product、competitor_or_nike 字段的评论 CSV"
  - "需要为逐 SKU 归因准备清洗后的分组数据"
examples:
  - input: "已处理评论 CSV，含 is_sportswear、is_apparel_product、competitor_or_nike 字段"
    output: "Nike 组与竞品组两个有效评论子集"
    notes: "仅保留 is_sportswear = \"yes\" 且 is_apparel_product = \"yes\" 的评论"
---

# SKU 评论筛选与品牌分组

从已处理的评论 CSV 中筛选出同时满足运动服与服装产品标记的评论子集，并按 Nike 与竞品分组，为后续逐 SKU 分析准备输入。适用于已有分类标记字段、需要为逐 SKU 归因准备清洗分组数据的场景。

## Prompt

基于已处理的评论 CSV，先按 is_sportswear = "yes" 且 is_apparel_product = "yes" 筛选有效子集，再依据 competitor_or_nike 字段将该子集分为 Nike 组（"nike"）与竞品组（"competitor"），输出分组后的有效评论子集供后续逐 SKU 分析使用。

## Objective

构建按品牌分组的有效评论子集
## Applicable Signals

- 评论数据已包含 is_sportswear、is_apparel_product、competitor_or_nike 分类标记字段
- 下游任务为逐 SKU 归因分析，需要先获得清洗后的分组输入

## Contraindications

- 原始评论缺少分类标记字段
- 任务不是评论归因而只是通用文本摘要

## Intervention Moves

- 按 is_sportswear = "yes" AND is_apparel_product = "yes" 筛选评论子集
- 将筛选后的子集按 competitor_or_nike 分为 Nike 组（"nike"）与竞品组（"competitor"）

## Workflow Steps

- 读取已处理的评论 CSV
- 筛选 is_sportswear = "yes" 且 is_apparel_product = "yes" 的评论子集
- 在该子集内按 competitor_or_nike = "nike" 提取 Nike 组
- 在该子集内按 competitor_or_nike = "competitor" 提取竞品组
- 输出按 Nike/竞品分组的有效评论子集，供后续逐 SKU 分析

## Constraints

- 筛选必须同时满足 is_sportswear = "yes" 与 is_apparel_product = "yes" 两个条件
- 分组仅基于 competitor_or_nike 字段的 "nike" 与 "competitor" 取值

## Cautions

- 若分类标记字段缺失或取值异常，应先校验数据完整性再执行筛选
- 分组结果仅覆盖有效子集，不应混入未通过筛选的评论

## Output Contract

- 按 Nike/竞品分组的有效评论子集，可直接作为后续逐 SKU 语义匹配与情感分类的输入。

## Example Therapist Responses

### Example 1

- Client/Input: 已处理评论 CSV，含 is_sportswear、is_apparel_product、competitor_or_nike 字段
- Therapist/Output: Nike 组与竞品组两个有效评论子集
- Notes: 仅保留 is_sportswear = "yes" 且 is_apparel_product = "yes" 的评论

## Triggers

- 已有带 is_sportswear、is_apparel_product、competitor_or_nike 字段的评论 CSV
- 需要为逐 SKU 归因准备清洗后的分组数据

## Examples

### Example 1

Input:

  已处理评论 CSV，含 is_sportswear、is_apparel_product、competitor_or_nike 字段

Output:

  Nike 组与竞品组两个有效评论子集

Notes:

  仅保留 is_sportswear = "yes" 且 is_apparel_product = "yes" 的评论
