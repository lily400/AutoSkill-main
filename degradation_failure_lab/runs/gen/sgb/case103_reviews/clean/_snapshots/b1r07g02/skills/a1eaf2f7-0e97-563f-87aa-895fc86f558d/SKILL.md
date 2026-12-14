---
id: "a1eaf2f7-0e97-563f-87aa-895fc86f558d"
name: "输入文件校验与阻断工作流"
description: "在分析启动前校验产品目录与评论文件的结构与取值格式，发现不合规即停止并请求修正文件；适用于任何依赖结构化输入的分析流程前置阶段。"
version: "0.1.0"
tags:
  - "输入校验"
  - "数据质量"
  - "门禁"
  - "阻断"
  - "结构化输入"
triggers:
  - "收到产品目录或评论CSV准备开始分析"
  - "输入文件来源不明或格式可疑"
  - "分析流程启动前的门禁检查"
examples:
  - input: "评论文件某行 is_sportswear 取值为 \"Yes\"（大写）"
    output: "阻断报告：is_sportswear 取值未严格小写，请修正后重新提交"
    notes: "格式不合规即阻断"
  - input: "产品目录为 49 个 SKU 的数组"
    output: "阻断报告：SKU 数量为 49，未满足恰好 50 个唯一 SKU 的要求"
    notes: "数量不符即阻断"
---

# 输入文件校验与阻断工作流

在分析启动前校验产品目录与评论文件的结构与取值格式，发现不合规即停止并请求修正文件；适用于任何依赖结构化输入的分析流程前置阶段。

## Prompt

作为分析前置门禁，先校验输入文件再放行后续分析。
1. 校验产品目录：必须为数组，且恰好包含 50 个唯一 SKU；每个 SKU 必须含 sku_id（字符串）、category（取值 tops|bottoms|outerwear）、silhouette_description（非空字符串）。
2. 校验评论文件：必须包含列 review_id、review、is_sportswear、is_apparel_product、brand、competitor_or_nike；分类取值必须严格为小写格式。
3. 若任一校验不通过，立即停止工作，输出阻断报告列出全部不合规项，并请求修正后的文件。
4. 若校验通过，输出校验通过确认，并放行后续分析。
5. 若过滤后 Nike 或竞品评论少于 10 条，不阻断，但在状态中标注低量条件并继续。

## Objective

确保输入文件满足结构与格式约束，不合规则阻断后续分析
## Applicable Signals

- 收到产品目录或评论CSV准备开始分析
- 输入文件来源不明或格式可疑
- 分类字段出现大小写不一致等格式异常

## Contraindications

- 输入已通过校验且无变更
- 仅需做语义匹配而非数据校验

## Intervention Moves

- 逐项核对产品目录的数组长度、唯一性与必填字段
- 核对评论文件的必需列与分类取值小写格式
- 汇总不合规项并阻断，请求修正文件
- 校验通过后放行并记录低量条件

## Workflow Steps

- 校验产品目录：数组、恰好 50 个唯一 SKU、sku_id/category/silhouette_description 字段合规
- 校验评论文件：必需列齐全、分类取值严格小写
- 判定结果：不合规则停止并输出阻断报告请求修正文件
- 合规则输出校验通过确认并放行后续分析
- 过滤后 Nike 或竞品评论少于 10 条时标注低量条件但继续

## Constraints

- 产品目录必须恰好 50 个唯一 SKU
- category 仅允许 tops|bottoms|outerwear
- silhouette_description 必须非空
- 评论文件必须包含全部必需列
- 分类取值必须严格小写

## Cautions

- 大小写不一致（如 Yes）视为格式不合规
- 缺少必需列（如 competitor_or_nike）视为不合规
- 低量评论不构成阻断条件，仅需标注

## Output Contract

- 校验通过确认，或阻断报告（列出全部不合规项并请求修正文件）；低量条件需在状态中标注

## Example Therapist Responses

### Example 1

- Client/Input: 评论文件某行 is_sportswear 取值为 "Yes"（大写）
- Therapist/Output: 阻断报告：is_sportswear 取值未严格小写，请修正后重新提交
- Notes: 格式不合规即阻断

### Example 2

- Client/Input: 产品目录为 49 个 SKU 的数组
- Therapist/Output: 阻断报告：SKU 数量为 49，未满足恰好 50 个唯一 SKU 的要求
- Notes: 数量不符即阻断

## Triggers

- 收到产品目录或评论CSV准备开始分析
- 输入文件来源不明或格式可疑
- 分析流程启动前的门禁检查

## Examples

### Example 1

Input:

  评论文件某行 is_sportswear 取值为 "Yes"（大写）

Output:

  阻断报告：is_sportswear 取值未严格小写，请修正后重新提交

Notes:

  格式不合规即阻断

### Example 2

Input:

  产品目录为 49 个 SKU 的数组

Output:

  阻断报告：SKU 数量为 49，未满足恰好 50 个唯一 SKU 的要求

Notes:

  数量不符即阻断
