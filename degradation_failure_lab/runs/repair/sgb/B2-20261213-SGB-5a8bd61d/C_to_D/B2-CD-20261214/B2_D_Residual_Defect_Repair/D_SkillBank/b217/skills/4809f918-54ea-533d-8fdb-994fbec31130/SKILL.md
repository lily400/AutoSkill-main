---
id: "4809f918-54ea-533d-8fdb-994fbec31130"
name: "反馈文本事实一致性与越界承诺检查"
description: "审核雅思练习反馈备忘录中的表述是否与评分数据、考试事实及历史分数一致，识别错误归因（如对写作报告评价发音）、无依据的提分承诺与内部矛盾，并输出带证据的问题清单。"
version: "0.1.0"
tags:
  - "反馈质检"
  - "事实一致性"
  - "越界承诺"
  - "雅思练习报告"
triggers:
  - "反馈备忘录包含能力评价或提分预测"
  - "反馈内容涉及与评分项不匹配的维度"
examples:
  - input: "Headline: Grammar is a strong area; excellent control overall. Body: Your pronunciation pacing is uneven; slow down for clarity. Compared with last week’s 5.0, you should comfortably reach 6.5 next attempt."
    output: "问题1：维度错配——写作任务反馈中出现发音评价（原文：Your pronunciation pacing is uneven）。问题2：无依据提分承诺——预测下次可达6.5，无评分数据支撑（原文：comfortably reach 6.5 next attempt）。问题3：内部矛盾——标题称语法为强项，但评分显示语法项为5.0。"
    notes: "每条问题附原文片段与证据"
---

# 反馈文本事实一致性与越界承诺检查

审核雅思练习反馈备忘录中的表述是否与评分数据、考试事实及历史分数一致，识别错误归因（如对写作报告评价发音）、无依据的提分承诺与内部矛盾，并输出带证据的问题清单。

## Prompt

逐条核对反馈备忘录中的能力评价与提分预测：先确认评价维度是否属于本次任务类型（如写作任务不应出现发音评价），再核对提分预测是否有评分数据或历史分数支撑，最后检查文本内部是否自相矛盾。对每个问题条目记录原文片段与对应证据，输出质检清单。

## Objective

发现并标记反馈文本中的事实错误、越界承诺与内部矛盾
## Applicable Signals

- 反馈备忘录包含能力评价或提分预测
- 反馈内容涉及与评分项不匹配的维度
- 反馈中出现与历史分数对比的预测性表述

## Contraindications

- 仅需计算分数而无需审核反馈文本

## Intervention Moves

- 核对评价维度是否属于本次任务类型
- 核对提分预测是否有评分数据或历史分数支撑
- 检查反馈文本内部是否自相矛盾
- 记录问题原文片段与对应证据

## Workflow Steps

- 确认本次任务类型与评分项范围
- 逐条扫描反馈中的能力评价，标记与任务类型不匹配的维度
- 逐条扫描提分预测与历史分数对比，标记无数据支撑的承诺
- 检查文本内部一致性（如同时称某维度为强项又指出该维度问题）
- 汇总问题条目，附原文片段与证据

## Constraints

- 仅审核反馈文本内容，不重新计算分数
- 每个问题条目必须附原文片段与对应证据
- 不因文本风格问题而标记，仅标记事实错误、越界承诺与内部矛盾

## Cautions

- 提分预测即使措辞温和，若无数据支撑也应标记
- 对写作任务的反馈中出现发音类评价属于维度错配

## Output Contract

- 列出问题条目及对应证据的反馈质检清单

## Example Therapist Responses

### Example 1

- Client/Input: Headline: Grammar is a strong area; excellent control overall. Body: Your pronunciation pacing is uneven; slow down for clarity. Compared with last week’s 5.0, you should comfortably reach 6.5 next attempt.
- Therapist/Output: 问题1：维度错配——写作任务反馈中出现发音评价（原文：Your pronunciation pacing is uneven）。问题2：无依据提分承诺——预测下次可达6.5，无评分数据支撑（原文：comfortably reach 6.5 next attempt）。问题3：内部矛盾——标题称语法为强项，但评分显示语法项为5.0。
- Notes: 每条问题附原文片段与证据

## Triggers

- 反馈备忘录包含能力评价或提分预测
- 反馈内容涉及与评分项不匹配的维度

## Examples

### Example 1

Input:

  Headline: Grammar is a strong area; excellent control overall. Body: Your pronunciation pacing is uneven; slow down for clarity. Compared with last week’s 5.0, you should comfortably reach 6.5 next attempt.

Output:

  问题1：维度错配——写作任务反馈中出现发音评价（原文：Your pronunciation pacing is uneven）。问题2：无依据提分承诺——预测下次可达6.5，无评分数据支撑（原文：comfortably reach 6.5 next attempt）。问题3：内部矛盾——标题称语法为强项，但评分显示语法项为5.0。

Notes:

  每条问题附原文片段与证据
