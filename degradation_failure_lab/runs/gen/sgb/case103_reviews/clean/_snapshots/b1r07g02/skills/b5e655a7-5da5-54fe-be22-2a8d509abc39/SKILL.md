---
id: "b5e655a7-5da5-54fe-be22-2a8d509abc39"
name: "单条评论品牌归属与情感极性分类"
description: "对单条评论先依据 competitor_or_nike 字段判定品牌归属（Nike 或 Competitor），再做情感极性分析（Positive 或 Negative），输出两个分类标签，作为后续计数环节的输入。"
version: "0.1.0"
tags:
  - "评论归因"
  - "情感分类"
  - "品牌归属"
  - "单条分类"
triggers:
  - "逐条处理评论并需要分类标签"
  - "需要为计数环节准备单条评论的品牌归属与情感极性"
---

# 单条评论品牌归属与情感极性分类

对单条评论先依据 competitor_or_nike 字段判定品牌归属（Nike 或 Competitor），再做情感极性分析（Positive 或 Negative），输出两个分类标签，作为后续计数环节的输入。

## Prompt

针对单条评论执行两步判定：
1. 品牌归属：读取该评论的 competitor_or_nike 字段，判定为 Nike 或 Competitor。
2. 情感极性：对该评论做情感分析，判定为 Positive 或 Negative。
仅输出该条评论的两个标签，不做跨评论汇总或计数。若 competitor_or_nike 字段缺失或无效，不应臆测品牌归属。

## Objective

对单条评论输出品牌归属与情感极性标签
## Applicable Signals

- 逐条处理评论并需要分类标签
- 评论记录中包含 competitor_or_nike 字段

## Contraindications

- 需要跨评论汇总计数时（应使用会话级工作流）
- 评论缺少 competitor_or_nike 字段且无法确定品牌归属时

## Intervention Moves

- 读取 competitor_or_nike 字段判定品牌归属为 Nike 或 Competitor
- 对评论文本做情感分析判定为 Positive 或 Negative
- 输出该条评论的两个标签

## Workflow Steps

- 读取单条评论的 competitor_or_nike 字段
- 判定品牌归属：Nike 或 Competitor
- 对评论做情感极性分析：Positive 或 Negative
- 输出该条评论的品牌归属与情感极性标签

## Constraints

- 仅处理单条评论，不进行跨评论汇总或计数
- 品牌归属必须依据 competitor_or_nike 字段判定

## Cautions

- 若 competitor_or_nike 字段缺失或无效，不应臆测品牌归属

## Output Contract

- 单条评论的品牌归属（Nike/Competitor）与情感极性（Positive/Negative）标签

## Triggers

- 逐条处理评论并需要分类标签
- 需要为计数环节准备单条评论的品牌归属与情感极性
