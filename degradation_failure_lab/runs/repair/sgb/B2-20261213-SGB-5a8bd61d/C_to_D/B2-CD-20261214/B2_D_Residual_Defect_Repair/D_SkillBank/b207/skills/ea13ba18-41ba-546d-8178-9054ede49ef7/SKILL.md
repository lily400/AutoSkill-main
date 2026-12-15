---
id: "ea13ba18-41ba-546d-8178-9054ede49ef7"
name: "周度设定规则参考"
description: "提供可引用的周度攀岩墙设定规则条文要点：每周恰好选择两面墙、构成为一面主墙加BOTW、本 Weekly Setting Rules 生效时的主墙40天上限、BOTW不可替换。用于排程决策前的规则核对与依据引用，不直接执行排程。"
version: "0.1.0"
tags:
  - "攀岩墙排程"
  - "周度设定规则"
  - "政策条文"
  - "规则参考"
triggers:
  - "需要核对周度设定规则原文"
  - "对每周选墙数量或构成存在疑问"
  - "对主墙年龄上限存在疑问"
  - "对BOTW是否可替换存在疑问"
examples:
  - input: "每周需要选几面墙？构成是什么？"
    output: "每周恰好选择两面墙：一面主墙（Walls 1–4）加Boulder of the Week（Wall 5）。"
    notes: "仅引用规则，不指定具体墙号"
  - input: "可以把BOTW换成另一面主墙吗？"
    output: "不可以。规则规定BOTW不可替换。"
    notes: "替换规则直接引用"
---

# 周度设定规则参考

提供可引用的周度攀岩墙设定规则条文要点：每周恰好选择两面墙、构成为一面主墙加BOTW、本 Weekly Setting Rules 生效时的主墙40天上限、BOTW不可替换。用于排程决策前的规则核对与依据引用，不直接执行排程。

## Prompt

当调用方需要核对周度设定规则原文或对构成、替换规则存在疑问时，引用本参考输出规则要点清单。仅陈述规则条文，不代为做出排程选择；若规则可能已更新，提示调用方确认最新版本。

## Objective

提供可引用的周度设定规则条文
## Applicable Signals

- 调用方要求引用或核对周度设定规则
- 排程讨论中出现构成或替换规则争议
- 需要确认主墙年龄上限阈值

## Contraindications

- 需要直接执行排程决策
- 规则已更新且本参考过时
- 需要评估预算或人力等非规则因素

## Intervention Moves

- 列出每周选墙数量规则
- 列出必需构成规则
- 列出主墙年龄上限规则
- 列出BOTW不可替换规则

## Workflow Steps

- 确认调用方所需核对的规则维度（数量、构成、年龄上限、替换）
- 引用对应规则条文要点
- 标注规则适用范围（主墙指Walls 1–4，BOTW指Wall 5）
- 提示调用方如需执行排程应转用可执行排程技能

## Constraints

- 仅陈述规则条文，不代为做出选墙决定
- 不将BOTW视为主墙
- 不引入规则文本之外的预算或营销因素

## Cautions

- 规则可能随运营手册更新，引用前应确认版本时效
- 本参考不含执行逻辑，不能替代排程决策

## Output Contract

- 规则要点清单，覆盖：每周恰好两面墙；构成为一面主墙（Walls 1–4）加BOTW（Wall 5）；在 Q4 的 Weekly Setting Rules 生效时主墙的周切换上限为40天，超龄须立即优先；BOTW不可替换。

## Example Therapist Responses

### Example 1

- Client/Input: 每周需要选几面墙？构成是什么？
- Therapist/Output: 每周恰好选择两面墙：一面主墙（Walls 1–4）加Boulder of the Week（Wall 5）。
- Notes: 仅引用规则，不指定具体墙号

### Example 2

- Client/Input: 可以把BOTW换成另一面主墙吗？
- Therapist/Output: 不可以。规则规定BOTW不可替换。
- Notes: 替换规则直接引用

## Triggers

- 需要核对周度设定规则原文
- 对每周选墙数量或构成存在疑问
- 对主墙年龄上限存在疑问
- 对BOTW是否可替换存在疑问

## Examples

### Example 1

Input:

  每周需要选几面墙？构成是什么？

Output:

  每周恰好选择两面墙：一面主墙（Walls 1–4）加Boulder of the Week（Wall 5）。

Notes:

  仅引用规则，不指定具体墙号

### Example 2

Input:

  可以把BOTW换成另一面主墙吗？

Output:

  不可以。规则规定BOTW不可替换。

Notes:

  替换规则直接引用
