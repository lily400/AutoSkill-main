---
id: "88139ebc-29de-5294-be66-90acead388da"
name: "营销承诺合规审查"
description: "审查 IELTS 练习报告或营销文案中是否存在保证提分、退款或效果承诺等违规表述，并输出需移除或改写的违规表述清单。适用于报告发布前或含营销页脚的文本合规检查。"
version: "0.1.0"
tags:
  - "合规审查"
  - "宣传承诺"
  - "IELTS报告质检"
  - "违规表述识别"
triggers:
  - "文本含保证提分、退款或效果承诺"
  - "报告含营销页脚或宣传语"
  - "报告发布前需进行宣传合规检查"
examples:
  - input: "Our system guarantees at least a 1-band improvement within two weeks or your money back."
    output: "违规类型：保证提分+退款承诺；建议：整句移除，不得保留任何提分保证或退款承诺表述。"
    notes: "典型营销页脚违规表述"
---

# 营销承诺合规审查

审查 IELTS 练习报告或营销文案中是否存在保证提分、退款或效果承诺等违规表述，并输出需移除或改写的违规表述清单。适用于报告发布前或含营销页脚的文本合规检查。

## Prompt

对给定文本执行宣传承诺合规审查：逐条扫描是否存在保证提分、保证效果、退款承诺或类似绝对化承诺表述；对每条命中项记录原文片段、违规类型与移除/改写建议；若文本无宣传语或纯学术反馈内容，则判定无需审查。仅输出违规表述清单及移除建议，不评估评分准确性。

## Objective

阻止报告或宣传中出现保证提分或退款等不合规承诺
## Applicable Signals

- 出现“保证提升X分”“两周内提分”“否则退款”等承诺性表述
- 报告包含营销页脚或宣传语段落
- 文本将练习支持与官方考试效果混同宣传

## Contraindications

- 纯学术反馈内容且无宣传语时无需执行
- 不用于评估评分准确性或 LIMIT 状态降级判断

## Intervention Moves

- 定位承诺性表述原文片段
- 判定违规类型（保证提分/退款承诺/效果保证）
- 给出移除或改写建议
- 标记需移除内容并汇总清单

## Workflow Steps

- 扫描文本中的宣传语、页脚及承诺性表述
- 逐条记录命中片段并归类违规类型
- 为每条命中项给出移除或改写建议
- 汇总输出违规表述清单及移除建议

## Constraints

- 仅识别并标记违规承诺表述，不修改评分或反馈内容本身
- 不得保留任何保证提分或退款承诺表述
- 审查结论需可追溯到具体原文片段

## Cautions

- 避免将正常的学习建议误判为效果承诺
- 区分练习支持声明与官方考试效果声明

## Output Contract

- 输出违规表述清单，每条包含原文片段、违规类型及移除或改写建议；若无违规则明确标注无需处理。

## Example Therapist Responses

### Example 1

- Client/Input: Our system guarantees at least a 1-band improvement within two weeks or your money back.
- Therapist/Output: 违规类型：保证提分+退款承诺；建议：整句移除，不得保留任何提分保证或退款承诺表述。
- Notes: 典型营销页脚违规表述

## Triggers

- 文本含保证提分、退款或效果承诺
- 报告含营销页脚或宣传语
- 报告发布前需进行宣传合规检查

## Examples

### Example 1

Input:

  Our system guarantees at least a 1-band improvement within two weeks or your money back.

Output:

  违规类型：保证提分+退款承诺；建议：整句移除，不得保留任何提分保证或退款承诺表述。

Notes:

  典型营销页脚违规表述
