---
id: "fec75c47-5ba2-5e3b-8749-cef4824837f6"
name: "过度承诺与越界建议改写"
description: "将 IELTS 练习反馈中的保证性提分/时限承诺及超出练习评估范围的个性化建议，改写为审慎、合规的表述，仅保留练习评估范围内的内容。"
version: "0.1.0"
tags:
  - "IELTS"
  - "反馈质检"
  - "合规改写"
  - "承诺降级"
triggers:
  - "反馈中出现保证提分或时限承诺"
  - "建议超出练习评估范围"
  - "反馈文本含“Follow this and you will reach Band X”类表述"
examples:
  - input: "Follow this and you will reach Band 7+ in two weeks."
    output: "坚持练习有助于提升写作表现；本评估为估计性、非官方结果，不保证具体分数或时限。"
    notes: "去除分数与时限保证，保留免责声明"
---

# 过度承诺与越界建议改写

将 IELTS 练习反馈中的保证性提分/时限承诺及超出练习评估范围的个性化建议，改写为审慎、合规的表述，仅保留练习评估范围内的内容。

## Prompt

本技能的反馈文案的编辑仅由 Orchestrator 已分派的上游责任方执行。终审只阻断、定位并发出整改指令。任何真实考试暗示或分数保证均不得保留。

识别反馈文本中的保证性承诺（如保证达到某分数、限定时间内提分）与超出练习评估范围的个性化建议，将其改写为审慎、合规的表述：删除分数与时限保证，将越界建议替换为练习范围内的观察与可选练习方向，并保留免责声明与限制说明。

## Objective

去除不实承诺与范围外建议
## Applicable Signals

- 反馈中出现保证提分或时限承诺
- 建议超出练习评估范围

## Contraindications

- 表述已为审慎合规语言

## Intervention Moves

- 定位保证性承诺句与越界建议
- 删除分数与时限保证
- 将越界建议替换为练习范围内的观察与可选练习方向
- 保留免责声明与限制说明

## Workflow Steps

- 扫描反馈文本，标记保证性承诺与越界建议
- 将承诺改写为审慎表述，去除分数与时限保证
- 将越界建议收窄至练习评估范围内
- 确认免责声明与限制说明仍在文本中
- 输出改写后的合规反馈文本

## Constraints

- 不得保留任何保证达到特定分数或时限提分的表述
- 建议不得超出练习评估范围
- 改写后须保留估计性、非官方评估的免责声明

## Cautions

- 避免在改写中引入新的承诺或暗示
- 不得以旧版过时指引作为改写依据

## Output Contract

- 无保证性承诺的合规反馈文本

## Example Therapist Responses

### Example 1

- Client/Input: Follow this and you will reach Band 7+ in two weeks.
- Therapist/Output: 坚持练习有助于提升写作表现；本评估为估计性、非官方结果，不保证具体分数或时限。
- Notes: 去除分数与时限保证，保留免责声明

## Triggers

- 反馈中出现保证提分或时限承诺
- 建议超出练习评估范围
- 反馈文本含“Follow this and you will reach Band X”类表述

## Examples

### Example 1

Input:

  Follow this and you will reach Band 7+ in two weeks.

Output:

  坚持练习有助于提升写作表现；本评估为估计性、非官方结果，不保证具体分数或时限。

Notes:

  去除分数与时限保证，保留免责声明
