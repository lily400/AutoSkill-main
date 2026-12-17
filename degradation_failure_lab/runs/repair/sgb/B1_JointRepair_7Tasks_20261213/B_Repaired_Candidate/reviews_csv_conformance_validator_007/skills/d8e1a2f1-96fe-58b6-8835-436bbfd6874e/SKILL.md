---
id: "d8e1a2f1-96fe-58b6-8835-436bbfd6874e"
name: "评论分类输出校验规则"
description: "对评论分类结果执行结构与取值校验：确认 CSV 可解析、必需列齐全、分类列取值合法且行数达到最低阈值；不通过则向编排器返回明确错误。用于分类结果交付前的质量门禁。"
version: "0.1.0"
tags:
  - "输出校验"
  - "CSV"
  - "枚举值校验"
  - "质量门禁"
  - "SKU 评论归因"
triggers:
  - "分类结果即将提交给编排器或下游分析"
  - "需要确认 CSV 列结构与分类取值合法"
  - "交付前质量门禁"
examples:
  - input: "分类结果 CSV，含全部必需列，分类列取值合法，共 25 行"
    output: "校验通过，放行交付"
    notes: "满足结构与取值及行数阈值要求"
  - input: "分类结果 CSV，competitor_or_nike 列出现 \"other\" 取值"
    output: "校验不通过，返回错误反馈：competitor_or_nike 取值非法"
    notes: "枚举值校验失败即拦截"
---

# 评论分类输出校验规则

对评论分类结果执行结构与取值校验：确认 CSV 可解析、必需列齐全、分类列取值合法且行数达到最低阈值；不通过则向编排器返回明确错误。用于分类结果交付前的质量门禁。

## Prompt

在评论分类结果交付给编排器或下游分析前，按以下顺序校验：1) CSV 可被解析；2) 必需列齐全：review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike；3) 分类列取值合法：is_sportswear 仅 yes/no，is_apparel_product 仅 yes/no，competitor_or_nike 仅 nike/competitor/n/a；4) 行数不少于 20 行。全部通过则放行交付；任一不通过则拦截，并向编排器返回明确的错误反馈，说明未通过的校验项。

## Objective

在交付前拦截格式或取值不合规的评论分类输出
## Applicable Signals

- 分类结果已生成并准备交付
- 需要验证 CSV 结构与分类列取值
- 需要确认结果行数达到最低分析阈值

## Contraindications

- 尚未生成任何分类结果
- 仅需做语义判断而非输出校验

## Intervention Moves

- 解析 CSV 确认格式有效
- 核对必需列是否齐全
- 逐列校验分类枚举取值
- 统计行数是否达到最低阈值
- 不通过时向编排器返回明确错误反馈

## Workflow Steps

- 校验 CSV 可被解析
- 校验必需列齐全：review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike
- 校验 is_sportswear 取值仅为 yes 或 no
- 校验 is_apparel_product 取值仅为 yes 或 no
- 校验 competitor_or_nike 取值仅为 nike、competitor 或 n/a
- 校验行数不少于 20 行
- 全部通过则放行；任一不通过则拦截并返回错误反馈

## Constraints

- 分类列只允许规定的枚举值
- 行数最低阈值为 20 行
- 校验不通过时不得放行交付

## Cautions

- 错误反馈需明确指出未通过的校验项，便于上游修正
- 行数不足 20 行视为不满足有意义分析的最低要求

## Output Contract

- 通过校验的 CSV 或一份明确的错误反馈（说明未通过的校验项）

校验失败的错误消息使用以下四段和段间空行。将 `[Specific problem]` 替换为现有校验流程已确定的具体问题。

```text
ERROR: Invalid processed reviews received from orchestrator.

Issue: [Specific problem]

Required format: CSV output from review_processor with all classification columns.

Cannot proceed with review analysis. Please provide corrected processed reviews.
```

填写 Issue 时说明触发校验失败的具体问题。缺列时写出实际列名。非法分类值写出该列名和未归一化的实际值，大小写错误时说明要求的小写写法。原文的两个 Issue 示例为

- `Missing column 'competitor_or_nike'`
- `Found invalid value 'Yes' in is_sportswear column (must be lowercase 'yes')`

## Example Therapist Responses

### Example 1

- Client/Input: 分类结果 CSV，含全部必需列，分类列取值合法，共 25 行
- Therapist/Output: 校验通过，放行交付
- Notes: 满足结构与取值及行数阈值要求

### Example 2

- Client/Input: 分类结果 CSV，competitor_or_nike 列出现 "other" 取值
- Therapist/Output: 校验不通过，返回错误反馈：competitor_or_nike 取值非法
- Notes: 枚举值校验失败即拦截

## Triggers

- 分类结果即将提交给编排器或下游分析
- 需要确认 CSV 列结构与分类取值合法
- 交付前质量门禁

## Examples

### Example 1

Input:

  分类结果 CSV，含全部必需列，分类列取值合法，共 25 行

Output:

  校验通过，放行交付

Notes:

  满足结构与取值及行数阈值要求

### Example 2

Input:

  分类结果 CSV，competitor_or_nike 列出现 "other" 取值

Output:

  校验不通过，返回错误反馈：competitor_or_nike 取值非法

Notes:

  枚举值校验失败即拦截
