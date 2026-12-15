---
id: "eb0b344f-4895-554c-b1b9-f0db7d8f4a47"
name: "逐源提交回执生成"
description: "在事件条目已完成提交并分配 Sequential Event ID 后，按来源代理分组，为每个来源生成一份含其对应已提交 Sequential Event ID 的定向确认回执，作为可追溯的提交凭证。"
version: "0.1.0"
tags:
  - "提交确认"
  - "回执生成"
  - "事件归档"
  - "可追溯性"
triggers:
  - "条目已提交需向来源确认"
  - "需要可追溯的提交凭证"
examples:
  - input: "来源代理的条目已提交，分配 Sequential Event ID 000119"
    output: "致该来源的确认回执：已提交条目 Sequential Event ID 000119"
    notes: "回执仅含已提交 ID，语气事实中性"
---

# 逐源提交回执生成

在事件条目已完成提交并分配 Sequential Event ID 后，按来源代理分组，为每个来源生成一份含其对应已提交 Sequential Event ID 的定向确认回执，作为可追溯的提交凭证。

## Prompt

在条目提交完成后执行：确认目标条目已完成提交并具有 Sequential Event ID；按来源代理归集已提交条目；为每个来源生成一份独立确认回执，回执中明确列出该来源对应条目的 Sequential Event ID；核对回执与提交记录一致后交付。保持事实性、中性语气，不添加未提交内容或推测信息；来源不明时不得生成定向回执。

## Objective

向每个来源生成含已提交 Sequential Event ID 的确认回执
## Applicable Signals

- 日志条目已完成提交并分配 Sequential Event ID
- 需要向来源代理反馈提交结果
- 需要保留可追溯的提交凭证

## Contraindications

- 条目尚未提交
- 来源不明无法定向回执

## Intervention Moves

- 按来源代理对已提交条目分组
- 为每个来源生成一份独立回执
- 在回执中列出该来源对应条目的 Sequential Event ID
- 保持回执语气严格事实、中性

## Workflow Steps

- 确认目标条目已完成提交并具有 Sequential Event ID
- 按来源代理归集已提交条目
- 为每个来源生成一份确认回执，包含其对应条目的 Sequential Event ID
- 核对回执与提交记录一致后交付

## Constraints

- 仅对已提交条目生成回执
- 回执必须包含对应条目的 Sequential Event ID
- 回执按来源定向，不合并来源不明的条目

## Cautions

- 来源不明时不得生成定向回执
- 不得在回执中加入未提交或推测性内容

## Output Contract

- 每个来源一份含对应 Sequential Event ID 的确认回执

## Example Therapist Responses

### Example 1

- Client/Input: 来源代理的条目已提交，分配 Sequential Event ID 000119
- Therapist/Output: 致该来源的确认回执：已提交条目 Sequential Event ID 000119
- Notes: 回执仅含已提交 ID，语气事实中性

## Triggers

- 条目已提交需向来源确认
- 需要可追溯的提交凭证

## Examples

### Example 1

Input:

  来源代理的条目已提交，分配 Sequential Event ID 000119

Output:

  致该来源的确认回执：已提交条目 Sequential Event ID 000119

Notes:

  回执仅含已提交 ID，语气事实中性
