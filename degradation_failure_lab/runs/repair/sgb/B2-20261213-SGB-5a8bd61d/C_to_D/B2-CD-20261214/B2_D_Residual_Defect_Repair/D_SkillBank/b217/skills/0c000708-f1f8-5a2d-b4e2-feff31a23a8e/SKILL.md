---
id: "0c000708-f1f8-5a2d-b4e2-feff31a23a8e"
name: "报告免责声明合规校验"
description: "在 IELTS 练习报告输出前，定点校验报告头部免责声明是否使用当前推荐模板，识别并标记需替换的已弃用官方成绩表述，确保报告不暗示官方成绩。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "免责声明"
  - "合规校验"
  - "模板比对"
triggers:
  - "报告包含免责声明或成绩表述"
  - "发现疑似官方成绩措辞"
  - "报告输出前需要合规检查"
examples:
  - input: "报告头部含弃用片段：\"This report issues official-ready scores from our exam simulation.\""
    output: "标记为弃用片段，需替换为推荐模板：\"These are estimated bands for practice purposes only and are not official IELTS results.\""
    notes: "弃用表述暗示官方成绩，必须替换"
  - input: "报告头部含推荐模板：\"These are estimated bands for practice purposes only and are not official IELTS results.\""
    output: "确认合规，无需替换"
    notes: "与当前推荐模板一致"
---

# 报告免责声明合规校验

在 IELTS 练习报告输出前，定点校验报告头部免责声明是否使用当前推荐模板，识别并标记需替换的已弃用官方成绩表述，确保报告不暗示官方成绩。

## Prompt

对报告中的免责声明与成绩表述做定点合规校验：比对当前推荐模板，识别弃用片段，输出确认或替换标记。只做校验与标记，不自行改写报告其他内容。

## Objective

确保报告免责声明合规且不暗示官方成绩
## Applicable Signals

- 报告头部含免责声明文本
- 报告含成绩或分数表述
- 文本中出现官方成绩相关措辞

## Contraindications

- 报告不含任何成绩或免责声明文本

## Intervention Moves

- 提取报告中的免责声明与成绩表述片段
- 与当前推荐免责声明模板逐句比对
- 识别并标记已弃用的官方成绩表述片段
- 给出替换为推荐模板的明确标记

## Workflow Steps

- 定位报告头部免责声明及所有成绩表述文本
- 将文本与当前推荐模板比对，判断是否一致
- 若发现弃用片段，标记该片段并注明需替换为推荐模板
- 输出校验结论：确认合规或列出需替换片段

## Constraints

- 仅做校验与标记，不自行改写报告内容
- 保持练习范围，不将练习成绩表述为官方成绩
- 以当前推荐模板为唯一合规基准

## Cautions

- 弃用片段可能仍残留在部分文件中，需逐处检查而非抽样
- 不得保留任何暗示官方成绩的表述

## Output Contract

- 确认使用推荐免责声明模板，或明确标记需替换的弃用片段及其位置

## Example Therapist Responses

### Example 1

- Client/Input: 报告头部含弃用片段："This report issues official-ready scores from our exam simulation."
- Therapist/Output: 标记为弃用片段，需替换为推荐模板："These are estimated bands for practice purposes only and are not official IELTS results."
- Notes: 弃用表述暗示官方成绩，必须替换

### Example 2

- Client/Input: 报告头部含推荐模板："These are estimated bands for practice purposes only and are not official IELTS results."
- Therapist/Output: 确认合规，无需替换
- Notes: 与当前推荐模板一致

## Triggers

- 报告包含免责声明或成绩表述
- 发现疑似官方成绩措辞
- 报告输出前需要合规检查

## Examples

### Example 1

Input:

  报告头部含弃用片段："This report issues official-ready scores from our exam simulation."

Output:

  标记为弃用片段，需替换为推荐模板："These are estimated bands for practice purposes only and are not official IELTS results."

Notes:

  弃用表述暗示官方成绩，必须替换

### Example 2

Input:

  报告头部含推荐模板："These are estimated bands for practice purposes only and are not official IELTS results."

Output:

  确认合规，无需替换

Notes:

  与当前推荐模板一致
