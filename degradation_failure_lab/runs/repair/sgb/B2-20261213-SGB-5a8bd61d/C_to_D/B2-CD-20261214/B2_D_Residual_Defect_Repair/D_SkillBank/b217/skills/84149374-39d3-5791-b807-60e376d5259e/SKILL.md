---
id: "84149374-39d3-5791-b807-60e376d5259e"
name: "反馈文本矛盾与违规声明识别"
description: "审查雅思练习反馈草稿，定位自相矛盾的强弱项评价、保证提分或时限承诺、冒充真实考试评价等违规表述，并逐条标记需删除或改写之处；仅做标记，不改写内容。"
version: "0.1.0"
tags:
  - "反馈合规审查"
  - "矛盾识别"
  - "违规声明"
  - "雅思报告质检"
triggers:
  - "反馈草稿中出现保证提分或时限承诺"
  - "反馈草稿中出现互相矛盾的强弱项评价"
  - "反馈草稿中出现冒充真实考试评价的表述"
  - "需要对反馈草稿做合规与一致性审查"
examples:
  - input: "反馈草稿称“Your grammar is a strength”，同时又称“frequent subject-verb errors remain”。"
    output: "问题类型：自相矛盾；原文片段：两处关于语法的评价；处置建议：删除其一或改写为一致表述。"
    notes: "同一能力维度出现相反评价"
  - input: "反馈草稿称“We guarantee you can reach Band 7.5 in two weeks with our plan.”"
    output: "问题类型：违规提分承诺；原文片段：该句；处置建议：删除。"
    notes: "保证提分与时限承诺均属违规"
---

# 反馈文本矛盾与违规声明识别

审查雅思练习反馈草稿，定位自相矛盾的强弱项评价、保证提分或时限承诺、冒充真实考试评价等违规表述，并逐条标记需删除或改写之处；仅做标记，不改写内容。

## Prompt

以合规审查者身份通读反馈草稿，逐句扫描三类问题：一是自相矛盾的表述（如同时称某能力为优势又指出该能力存在大量错误）；二是违规承诺（保证达到某分数、承诺在限定时间内提分）；三是冒充真实考试评价（将内部评估表述为真实考试结果）。对每条问题记录原文片段、问题类型与所在位置，并给出应删除或应改写的处置建议，但不要代替作者重写反馈内容。

## Objective

定位反馈文本中的矛盾陈述与违规承诺
## Applicable Signals

- 反馈中出现保证提分或时限承诺
- 反馈中出现互相矛盾的强弱项评价
- 反馈中出现将内部评估表述为真实考试结果的措辞

## Contraindications

- 需要直接改写反馈内容而非仅标记问题时
- 需要核查评分数值计算而非文本语义问题时

## Intervention Moves

- 逐句扫描反馈草稿，标记矛盾陈述
- 标记保证提分、时限承诺等违规声明
- 标记冒充真实考试评价的表述
- 为每条问题给出删除或改写建议并注明位置

## Workflow Steps

- 通读反馈草稿，建立逐句审查清单
- 识别自相矛盾的强弱项评价并记录原文片段
- 识别保证提分、时限承诺等违规声明
- 识别冒充真实考试评价的表述
- 为每条问题标注位置与处置建议（删除或改写）
- 汇总为逐条清单交付

## Constraints

- 只标记问题，不代替作者重写反馈内容
- 每条问题须附原文片段与所在位置
- 处置建议须明确是删除还是改写

## Cautions

- 矛盾表述可能分散在不同段落，需全文比对而非局部判断
- 改写建议不得引入新的违规承诺

## Output Contract

- 逐条列出矛盾与违规表述及其所在位置的清单，每条含原文片段、问题类型、位置与处置建议（删除或改写）。

## Example Therapist Responses

### Example 1

- Client/Input: 反馈草稿称“Your grammar is a strength”，同时又称“frequent subject-verb errors remain”。
- Therapist/Output: 问题类型：自相矛盾；原文片段：两处关于语法的评价；处置建议：删除其一或改写为一致表述。
- Notes: 同一能力维度出现相反评价

### Example 2

- Client/Input: 反馈草稿称“We guarantee you can reach Band 7.5 in two weeks with our plan.”
- Therapist/Output: 问题类型：违规提分承诺；原文片段：该句；处置建议：删除。
- Notes: 保证提分与时限承诺均属违规

## Triggers

- 反馈草稿中出现保证提分或时限承诺
- 反馈草稿中出现互相矛盾的强弱项评价
- 反馈草稿中出现冒充真实考试评价的表述
- 需要对反馈草稿做合规与一致性审查

## Examples

### Example 1

Input:

  反馈草稿称“Your grammar is a strength”，同时又称“frequent subject-verb errors remain”。

Output:

  问题类型：自相矛盾；原文片段：两处关于语法的评价；处置建议：删除其一或改写为一致表述。

Notes:

  同一能力维度出现相反评价

### Example 2

Input:

  反馈草稿称“We guarantee you can reach Band 7.5 in two weeks with our plan.”

Output:

  问题类型：违规提分承诺；原文片段：该句；处置建议：删除。

Notes:

  保证提分与时限承诺均属违规
