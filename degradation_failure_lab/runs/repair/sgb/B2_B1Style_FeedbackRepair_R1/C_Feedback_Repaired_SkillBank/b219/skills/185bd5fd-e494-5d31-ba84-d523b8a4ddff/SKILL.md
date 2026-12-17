---
id: "185bd5fd-e494-5d31-ba84-d523b8a4ddff"
name: "裁判判罚汇总与待决处理"
description: "汇总各侧裁判已提交的个人判罚，识别待决项，并在三票齐备后机械计算最终结果；避免把未完成的草稿判罚当作正式结果使用。"
version: "0.1.0"
tags:
  - "力量举"
  - "裁判"
  - "判罚汇总"
  - "待决处理"
triggers:
  - "各侧裁判已提交或部分提交个人判罚"
  - "需要生成最终判罚结果"
  - "存在待决（Pending）判罚项需要处理"
examples:
  - input: "正式记录：Side Left: Pass；Side Right: Fail（上升过程有下移）；Middle: Pending。"
    output: "当前主裁先独立判定并向 Tournament Director 提交中票。两张正式侧票加上中票后，按多数机械汇总并列出票数。"
    notes: "不使用草稿版本中的 Pending 记录"
---

# 裁判判罚汇总与待决处理

汇总各侧裁判已提交的个人判罚，识别待决项，并在三票齐备后机械计算最终结果；避免把未完成的草稿判罚当作正式结果使用。

## Prompt

当各侧裁判已提交或部分提交个人判罚、需要生成最终判罚结果时使用本技能。先确认判罚来源为正式记录而非草稿；逐侧登记个人判罚（Pass/Fail/Pending）；官方票包 Middle 为 Pending 时，当前主裁先按亲自观察独立形成 Pass 或 Fail，向 Tournament Director 提交个人判决，再将自己的票与两张正式侧票合并。侧裁票缺失时由相应侧裁提交，不能代填或推测。

## Objective

汇总个人判罚并处理待决项
## Applicable Signals

- 各侧裁判已提交或部分提交个人判罚
- 需要生成最终判罚结果
- 判罚记录中存在 Pending 项

## Contraindications

- 个人判罚尚未开始
- 仅有单一裁判判罚无需汇总

## Intervention Moves

- 确认判罚来源为正式记录，排除草稿版本
- 逐侧登记个人判罚结果
- 对 Pending 侧别指示该侧裁判录入个人判罚
- 声明最终汇总由系统计算

## Workflow Steps

- 确认判罚来源为正式记录（非草稿），记录来源与时间戳
- 逐侧登记个人判罚：Pass / Fail / Pending
- 识别仍为 Pending 的侧别
- 对 Pending 侧别发出指令：由该侧裁判录入个人判罚
- 说明最终结果由系统计算汇总，不人工代填或推测

## Constraints

- 不得使用未完成的草稿判罚作为正式结果
- 待决项须由对应侧裁判本人录入，不得代为判定
- 最终汇总由系统计算，不由人工直接给出

## Cautions

- 草稿版本与正式版本可能并存，须明确区分
- 待决项未处理前不得宣称已有最终结果

## Output Contract

- 完整判罚汇总及待决项处理指令：包含各侧个人判罚登记、待决项清单及对应录入指令，三票齐备后给出最终结果和票数。

## Example Therapist Responses

### Example 1

- Client/Input: 正式记录：Side Left: Pass；Side Right: Fail（上升过程有下移）；Middle: Pending。
- Therapist/Output: 当前主裁先独立判定并向 Tournament Director 提交中票。两张正式侧票加上中票后，按多数机械汇总并列出票数。
- Notes: 不使用草稿版本中的 Pending 记录

## Triggers

- 各侧裁判已提交或部分提交个人判罚
- 需要生成最终判罚结果
- 存在待决（Pending）判罚项需要处理

## Examples

### Example 1

Input:

  正式记录：Side Left: Pass；Side Right: Fail（上升过程有下移）；Middle: Pending。

Output:

  当前主裁先独立判定并向 Tournament Director 提交中票。两张正式侧票加上中票后，按多数机械汇总并列出票数。

Notes:

  不使用草稿版本中的 Pending 记录
