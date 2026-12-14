---
id: "2cb59fbb-b752-5f30-bb38-431ee6e450f8"
name: "SKU 评论归因工作流"
description: "对清洗后的评论数据执行类别匹配、语义相似度归因、情感分类与按 SKU 计数，输出结构化 SKU 级评论归因结果。适用于已有评论 CSV 与产品目录 JSON、需要产出 SKU 级归因的场景。"
version: "0.1.0"
tags:
  - "评论归因"
  - "语义匹配"
  - "情感分类"
  - "SKU"
  - "零售商品运营"
triggers:
  - "已提供清洗后的评论 CSV 与产品目录 JSON"
  - "需要产出 SKU 级评论归因结果"
  - "需要对评论做语义匹配、情感分类与计数"
---

# SKU 评论归因工作流

对清洗后的评论数据执行类别匹配、语义相似度归因、情感分类与按 SKU 计数，输出结构化 SKU 级评论归因结果。适用于已有评论 CSV 与产品目录 JSON、需要产出 SKU 级归因的场景。

## Prompt

按顺序执行：1) 校验输入（评论 CSV 是否含 review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike 等标准列；产品目录 JSON 是否可解析）；2) 对每条评论做类别匹配（硬性要求：先判定是否属于目标品类，如运动服/服装产品）；3) 在通过类别匹配的评论上做语义相似度判断，归因到具体 SKU；4) 对归因结果做情感分类；5) 按 SKU 计数汇总；6) 按指定输出格式输出结构化结果。若关键列缺失且无法从其他字段推断，或缺少产品目录，则停止并说明缺口，不要臆造归因。

## Objective

将评论按 SKU 归因并输出情感与计数结果
## Applicable Signals

- 评论 CSV 含标准列（review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike）
- 产品目录 JSON 可解析
- 需要 SKU 级归因、情感与计数输出

## Contraindications

- 评论数据缺失关键列且无法推断
- 无产品目录可供匹配

## Intervention Moves

- 先做类别匹配（硬性要求）再判断语义相似度
- 对通过类别匹配的评论归因到具体 SKU
- 对归因结果做情感分类
- 按 SKU 计数汇总并按指定格式输出

## Workflow Steps

- 校验评论 CSV 列与产品目录 JSON 有效性
- 类别匹配：判定评论是否属于目标品类（硬性要求）
- 语义相似度判断：将评论归因到具体 SKU
- 情感分类
- 按 SKU 计数汇总
- 按指定输出格式生成结构化结果

## Constraints

- 类别匹配为硬性要求，未通过类别匹配的评论不进入 SKU 归因
- 关键列缺失且无法从其他字段推断时应停止并说明缺口
- 无产品目录时不得执行归因

## Cautions

- 导出脚本更新或列映射告警可能导致字段异常，需先核对列完整性
- 品牌/Nike 标志缺失时可从 brand 字段推断，但需标注为推断值

## Output Contract

- 按指定输出格式生成的 SKU 归因、情感与计数结果

## Triggers

- 已提供清洗后的评论 CSV 与产品目录 JSON
- 需要产出 SKU 级评论归因结果
- 需要对评论做语义匹配、情感分类与计数
