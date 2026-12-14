---
id: "f49947f6-d3bd-5cb6-8c49-766bf4f6da4d"
name: "评论子集筛选与分组"
description: "从已分类评论 CSV 中按 is_sportswear=yes 且 is_apparel_product=yes 过滤，再按 competitor_or_nike 拆分为 Nike 与竞品两个子集，供后续归因分析使用。"
version: "0.1.0"
tags:
  - "评论预处理"
  - "条件过滤"
  - "分组"
  - "SKU 评论归因"
triggers:
  - "已有含 is_sportswear、is_apparel_product、competitor_or_nike 列的评论 CSV"
  - "需要区分 Nike 与竞品评论进行对比分析"
examples:
  - input: "已分类评论 CSV，含 is_sportswear、is_apparel_product、competitor_or_nike 列"
    output: "Nike 子集（competitor_or_nike=\"nike\"）与竞品子集（competitor_or_nike=\"competitor\"），均仅含 is_sportswear=\"yes\" 且 is_apparel_product=\"yes\" 的行"
---

# 评论子集筛选与分组

从已分类评论 CSV 中按 is_sportswear=yes 且 is_apparel_product=yes 过滤，再按 competitor_or_nike 拆分为 Nike 与竞品两个子集，供后续归因分析使用。

## Prompt

接收已分类评论 CSV，先校验必需列（review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike）是否存在；保留 is_sportswear="yes" 且 is_apparel_product="yes" 的行；再按 competitor_or_nike 拆分为 Nike 子集（="nike"）与竞品子集（="competitor"），其余值不纳入任一子集。输出两个子集并报告各自行数。

## Objective

生成符合运动服饰条件的 Nike 与竞品评论子集
## Applicable Signals

- 输入为 review_processor 输出的已分类评论 CSV
- 存在 is_sportswear、is_apparel_product、competitor_or_nike 字段
- 下游需要 Nike 与竞品对比分析

## Contraindications

- 评论尚未完成运动服饰与品牌分类
- 缺少 competitor_or_nike 字段

## Intervention Moves

- 校验必需列完整性
- 按 is_sportswear=yes 且 is_apparel_product=yes 过滤
- 按 competitor_or_nike 拆分为 nike 与 competitor 两个子集
- 报告各子集行数

## Workflow Steps

- 读取已分类评论 CSV，确认包含 review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike 列
- 过滤保留 is_sportswear="yes" 且 is_apparel_product="yes" 的行
- 在过滤结果中按 competitor_or_nike="nike" 生成 Nike 子集
- 在过滤结果中按 competitor_or_nike="competitor" 生成竞品子集
- 输出两个子集及各自行数

## Constraints

- 仅分析 is_sportswear="yes" 且 is_apparel_product="yes" 的评论
- competitor_or_nike 为 "n/a" 或其他值的行不进入任一子集

## Cautions

- 字段缺失或取值异常时应先报告而非静默丢弃
- 过滤条件为硬性要求，不得放宽

## Output Contract

- 两个已过滤的评论子集（Nike 与竞品），各自保留原始列结构，并附行数统计。

## Example Therapist Responses

### Example 1

- Client/Input: 已分类评论 CSV，含 is_sportswear、is_apparel_product、competitor_or_nike 列
- Therapist/Output: Nike 子集（competitor_or_nike="nike"）与竞品子集（competitor_or_nike="competitor"），均仅含 is_sportswear="yes" 且 is_apparel_product="yes" 的行

## Triggers

- 已有含 is_sportswear、is_apparel_product、competitor_or_nike 列的评论 CSV
- 需要区分 Nike 与竞品评论进行对比分析

## Examples

### Example 1

Input:

  已分类评论 CSV，含 is_sportswear、is_apparel_product、competitor_or_nike 列

Output:

  Nike 子集（competitor_or_nike="nike"）与竞品子集（competitor_or_nike="competitor"），均仅含 is_sportswear="yes" 且 is_apparel_product="yes" 的行
