---
id: "9a816f6a-067a-549e-93a3-57c66c5f2c96"
name: "混合情感评论极性判定规则"
description: "当一条评论同时包含正面与负面表述时，按主次倾向与保守默认规则判定其整体情感极性，输出单一可复现的 positive 或 negative 标签。用于评论情感分类阶段，确保混合评论归类一致。"
version: "0.1.0"
tags:
  - "情感分类"
  - "混合评论"
  - "极性判定"
  - "保守默认"
  - "SKU 评论归因"
triggers:
  - "评论同时含正面与负面表述"
  - "需要为混合评论输出单一极性标签"
  - "情感分类阶段遇到正负并存的评论"
examples:
  - input: "产品保暖且时尚，但洗几次后起球，价格也偏高"
    output: "negative"
    notes: "耐久性问题显著，判为负面主导"
---

# 混合情感评论极性判定规则

当一条评论同时包含正面与负面表述时，按主次倾向与保守默认规则判定其整体情感极性，输出单一可复现的 positive 或 negative 标签。用于评论情感分类阶段，确保混合评论归类一致。

## Prompt

对同时含正面与负面表述的评论执行极性判定：
1. 识别评论中的正面表述与负面表述。
2. 判断主次倾向：若整体以正面为主、仅有次要批评，判为 positive；若整体以负面为主、仅有次要称赞，判为 negative。
3. 若正负表述势均力敌，默认判为 negative（保守优先，避免误判）。
4. 输出单一极性标签，并简要说明判定依据（如指出主导性问题）。
仅处理混合情感评论；情感单一明确的评论不适用本规则。

## Objective

对正负情感并存的评论给出单一、可复现的情感极性判定
## Applicable Signals

- 评论同时包含正面与负面表述
- 需要为混合评论输出单一极性标签

## Contraindications

- 评论情感单一明确
- 评论内容缺失或无法解析

## Intervention Moves

- 识别正面表述与负面表述
- 判断主次倾向：正面为主判 positive，负面为主判 negative
- 正负势均力敌时默认判 negative
- 输出单一极性标签并附判定依据

## Workflow Steps

- 识别评论中的正面表述与负面表述
- 判断主次倾向：整体以正面为主、仅有次要批评则判 positive；整体以负面为主、仅有次要称赞则判 negative
- 若正负表述势均力敌，默认判 negative（保守优先，避免误判）
- 输出单一极性标签并简要说明判定依据

## Constraints

- 每条混合评论只输出一个极性标签
- 势均力敌时一律默认 negative
- 判定需可复现，依据须指向主导性表述

## Cautions

- 显著问题（如耐久性缺陷）应视为负面主导，即使评论含正面表述

## Output Contract

- 每条混合评论被标注为 positive 或 negative，并附判定依据

## Example Therapist Responses

### Example 1

- Client/Input: 产品保暖且时尚，但洗几次后起球，价格也偏高
- Therapist/Output: negative
- Notes: 耐久性问题显著，判为负面主导

## Triggers

- 评论同时含正面与负面表述
- 需要为混合评论输出单一极性标签
- 情感分类阶段遇到正负并存的评论

## Examples

### Example 1

Input:

  产品保暖且时尚，但洗几次后起球，价格也偏高

Output:

  negative

Notes:

  耐久性问题显著，判为负面主导
