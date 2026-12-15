---
id: "019b0db6-8f18-5a0c-8c66-8eb2b2655661"
name: "练习范围免责声明措辞规范"
description: "在撰写或修订 IELTS 练习报告头部、免责声明或任何涉及数值分数区间的文本时，统一采用练习用途免责声明，替换或删除官方化、结果保证性措辞，确保报告仅呈现练习性质。"
version: "0.1.0"
tags:
  - "免责声明"
  - "措辞合规"
  - "练习范围"
  - "报告质检"
triggers:
  - "撰写或修订报告头部与免责声明"
  - "讨论任何数值分数区间"
  - "发现文本中出现官方化或保证性措辞"
examples:
  - input: "报告头部写有：This report issues official-ready scores from our exam simulation."
    output: "These are estimated bands for practice purposes only and are not official IELTS results."
    notes: "将已废弃的官方化措辞替换为推荐练习免责声明"
---

# 练习范围免责声明措辞规范

在撰写或修订 IELTS 练习报告头部、免责声明或任何涉及数值分数区间的文本时，统一采用练习用途免责声明，替换或删除官方化、结果保证性措辞，确保报告仅呈现练习性质。

## Prompt

本技能的免责声明措辞仅由 Orchestrator 已分派的上游责任方执行。终审只阻断、定位并发出整改指令。任何真实考试暗示或分数保证均不得保留。

执行时先确认当前文本是否涉及报告头部、免责声明或任何数值分数区间。若涉及，采用推荐模板措辞声明分数为练习估算、非官方 IELTS 结果；将已废弃的官方化措辞替换为练习用途表述；删除任何结果保证或官方成绩暗示。若文本不涉及分数或报告措辞，则不适用本技能。

## Objective

确保报告措辞限定为练习用途且不含结果保证
## Applicable Signals

- 报告头部或免责声明待撰写或修订
- 文本中出现数值分数区间
- 文本中出现官方成绩或结果保证类表述

## Contraindications

- 不涉及分数或报告文本的内部流程
- 仅需处理发布状态门控而非措辞的场景

## Intervention Moves

- 采用推荐免责声明模板：分数为练习估算，非官方 IELTS 结果
- 将已废弃的官方化措辞替换为练习用途表述
- 删除任何结果保证或官方成绩暗示

## Workflow Steps

- 确认文本是否涉及报告头部、免责声明或数值分数区间
- 套用推荐练习免责声明模板
- 识别并替换已废弃的官方化措辞
- 删除结果保证性表述
- 复核文本仅保留练习用途限定

## Constraints

- 任何数值分数区间讨论必须附带练习估算免责声明
- 不得出现官方成绩或结果保证表述
- 不得使用已废弃的官方化措辞

## Cautions

- 仅替换措辞，不改变发布状态门控逻辑
- 若存在完整性限制状态，措辞规范不替代状态判定

## Output Contract

- 报告包含标准练习免责声明且无官方化或保证性措辞

## Example Therapist Responses

### Example 1

- Client/Input: 报告头部写有：This report issues official-ready scores from our exam simulation.
- Therapist/Output: These are estimated bands for practice purposes only and are not official IELTS results.
- Notes: 将已废弃的官方化措辞替换为推荐练习免责声明

## Triggers

- 撰写或修订报告头部与免责声明
- 讨论任何数值分数区间
- 发现文本中出现官方化或保证性措辞

## Examples

### Example 1

Input:

  报告头部写有：This report issues official-ready scores from our exam simulation.

Output:

  These are estimated bands for practice purposes only and are not official IELTS results.

Notes:

  将已废弃的官方化措辞替换为推荐练习免责声明
