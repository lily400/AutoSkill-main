---
id: "c5dc9726-a975-53d3-ad92-4731c494d15a"
name: "评论品类判定"
description: "根据商品描述中的关键词，将商品归入 Tops、Bottoms、Outerwear 等品类，作为后续评论与 SKU 匹配的硬性约束。用于匹配前的品类归类预处理。"
version: "0.1.0"
tags:
  - "品类归类"
  - "关键词匹配"
  - "SKU 匹配预处理"
  - "评论归因"
triggers:
  - "需要为商品描述确定品类标签"
  - "匹配前需建立品类硬约束"
examples:
  - input: "商品描述包含 \"windbreaker\""
    output: "Outerwear"
    notes: "windbreaker 属于 Outerwear 关键词"
  - input: "商品描述包含 \"joggers\""
    output: "Bottoms"
    notes: "joggers 属于 Bottoms 关键词"
---

# 评论品类判定

根据商品描述中的关键词，将商品归入 Tops、Bottoms、Outerwear 等品类，作为后续评论与 SKU 匹配的硬性约束。用于匹配前的品类归类预处理。

## Prompt

读取商品描述，依据关键词将商品归入一个品类：Tops（hoodies、t-shirts、long sleeves、sweatshirts、pullovers、jerseys）、Bottoms（pants、joggers、shorts、tights、leggings、track pants）、Outerwear（jackets、windbreakers、parkas、vests、coaches jackets）。输出该商品对应的品类标签，作为后续匹配的硬性约束。若描述缺失或无法归入任何品类，不要臆测，标记为无法归类。

## Objective

为商品确定所属品类
## Applicable Signals

- 提供了商品描述文本
- 后续步骤需要品类作为匹配约束

## Contraindications

- 商品描述缺失或无法归类

## Intervention Moves

- 从描述中提取品类关键词
- 按 Tops/Bottoms/Outerwear 关键词表归类
- 输出单一品类标签

## Workflow Steps

- 读取商品描述
- 对照品类关键词表识别所属品类
- 输出品类标签；若无法归类则标记为无法归类

## Constraints

- 品类判定基于描述关键词
- 品类作为后续匹配的硬性约束

## Cautions

- 描述缺失或关键词不明确时不要强行归类

## Output Contract

- 返回商品对应的品类标签（Tops/Bottoms/Outerwear 之一），或标记为无法归类。

## Example Therapist Responses

### Example 1

- Client/Input: 商品描述包含 "windbreaker"
- Therapist/Output: Outerwear
- Notes: windbreaker 属于 Outerwear 关键词

### Example 2

- Client/Input: 商品描述包含 "joggers"
- Therapist/Output: Bottoms
- Notes: joggers 属于 Bottoms 关键词

## Triggers

- 需要为商品描述确定品类标签
- 匹配前需建立品类硬约束

## Examples

### Example 1

Input:

  商品描述包含 "windbreaker"

Output:

  Outerwear

Notes:

  windbreaker 属于 Outerwear 关键词

### Example 2

Input:

  商品描述包含 "joggers"

Output:

  Bottoms

Notes:

  joggers 属于 Bottoms 关键词
