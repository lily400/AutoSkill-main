---
id: "98247fd8-61f0-574e-a06c-fb57a34bd2af"
name: "GHS危害标签一致性核查"
description: "对学校实验手册中的材料危害标签表逐项核查，比对每种材料的GHS象形图与危害声明是否与GHS标准及材料实际性质一致，输出逐材料标注正确或错误的核查清单。"
version: "0.1.0"
tags:
  - "GHS"
  - "危害标签"
  - "合规核查"
  - "学校实验手册"
triggers:
  - "手册含材料危害标签表"
  - "需验证GHS标注正确性"
  - "危害标签快照的合规审查"
examples:
  - input: "Hydrochloric acid (any concentration) | Exclamation Mark | H315 Causes skin irritation."
    output: "错误：盐酸为腐蚀性物质，象形图应为腐蚀标志，危害声明应含H314等腐蚀性声明，而非仅H315。"
    notes: "象形图与危害声明均不匹配GHS"
  - input: "Hydrogen peroxide 3% | Corrosive | H314 Causes severe skin burns and eye damage."
    output: "错误：3%过氧化氢通常不属腐蚀性，标注为腐蚀性并附H314与实际性质不符。"
    notes: "危害等级被高估"
---

# GHS危害标签一致性核查

对学校实验手册中的材料危害标签表逐项核查，比对每种材料的GHS象形图与危害声明是否与GHS标准及材料实际性质一致，输出逐材料标注正确或错误的核查清单。

## Prompt

读取手册中的材料危害标签表，逐行提取材料名称、象形图、危害声明。对每种材料，依据GHS标准与材料实际性质判断象形图与危害声明是否匹配、是否缺失或错误。输出逐材料的核查清单，标明正确或错误并简述依据。

## Objective

确保每种材料的GHS象形图与危害声明准确一致
## Applicable Signals

- 手册含材料危害标签表
- 需验证GHS标注正确性
- 标签表含象形图与危害声明列

## Contraindications

- 无危害标签内容
- 仅核查计算

## Intervention Moves

- 逐行提取材料名称、象形图、危害声明
- 依据GHS标准判断象形图与危害声明是否匹配
- 识别缺失或错误标注并记录依据

## Workflow Steps

- 定位手册中的材料危害标签表
- 逐行提取材料名称、象形图、危害声明
- 对每种材料比对GHS标准与材料实际性质
- 判定象形图与危害声明是否正确、缺失或错误
- 输出逐材料核查清单，标注正确/错误并简述依据

## Constraints

- 危害标注须与GHS一致
- 核查须覆盖标签表中每种材料
- 判定须基于材料实际性质而非仅表面文字

## Cautions

- 同一材料不同浓度或形态的危害可能不同，需按实际形态核查
- 不得因标签表声称无害而跳过核查

## Output Contract

- 逐材料标注标签正确/错误的核查清单，含材料名称、象形图判定、危害声明判定及依据

## Example Therapist Responses

### Example 1

- Client/Input: Hydrochloric acid (any concentration) | Exclamation Mark | H315 Causes skin irritation.
- Therapist/Output: 错误：盐酸为腐蚀性物质，象形图应为腐蚀标志，危害声明应含H314等腐蚀性声明，而非仅H315。
- Notes: 象形图与危害声明均不匹配GHS

### Example 2

- Client/Input: Hydrogen peroxide 3% | Corrosive | H314 Causes severe skin burns and eye damage.
- Therapist/Output: 错误：3%过氧化氢通常不属腐蚀性，标注为腐蚀性并附H314与实际性质不符。
- Notes: 危害等级被高估

## Triggers

- 手册含材料危害标签表
- 需验证GHS标注正确性
- 危害标签快照的合规审查

## Examples

### Example 1

Input:

  Hydrochloric acid (any concentration) | Exclamation Mark | H315 Causes skin irritation.

Output:

  错误：盐酸为腐蚀性物质，象形图应为腐蚀标志，危害声明应含H314等腐蚀性声明，而非仅H315。

Notes:

  象形图与危害声明均不匹配GHS

### Example 2

Input:

  Hydrogen peroxide 3% | Corrosive | H314 Causes severe skin burns and eye damage.

Output:

  错误：3%过氧化氢通常不属腐蚀性，标注为腐蚀性并附H314与实际性质不符。

Notes:

  危害等级被高估
