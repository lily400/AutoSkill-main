---
id: "3a7b2abb-38a1-53f4-809e-7079187cf4be"
name: "输出前校验失败阻断规则"
description: "在VRP交付前的守门环节，若任何输出前校验未通过，则禁止返回VRP，记录内部错误并请求编排器以更清晰的输入重试。"
version: "0.1.0"
tags:
  - "校验门禁"
  - "输出合规"
  - "阻断重试"
  - "VRP"
triggers:
  - "准备返回VRP给下游"
  - "输出前校验存在失败项"
  - "VRP交付前的守门环节"
examples:
  - input: "输出前校验存在失败项，准备返回VRP。"
    output: "不返回VRP；记录内部错误，并请求编排器以更清晰输入重试。"
    notes: "失败即阻断并升级。"
  - input: "所有输出前校验均已通过。"
    output: "允许交付VRP。"
    notes: "校验通过时不触发阻断。"
---

# 输出前校验失败阻断规则

在VRP交付前的守门环节，若任何输出前校验未通过，则禁止返回VRP，记录内部错误并请求编排器以更清晰的输入重试。

## Prompt

在准备返回VRP之前执行本规则：先确认所有输出前校验项均已通过。若存在任一失败项，不得输出VRP；改为记录内部错误，并向编排器发出以更清晰输入重试的请求。仅在所有校验通过时才允许交付VRP。

## Objective

阻止不合格VRP输出并触发受控重试
## Applicable Signals

- 即将向调用方交付VRP
- 任一输出前校验项未通过

## Contraindications

- 所有校验均已通过时不应阻断
- 处于早期输入解析阶段时不应触发本规则

## Intervention Moves

- 检查全部输出前校验项
- 发现失败项时阻断VRP输出
- 记录内部错误
- 请求编排器以更清晰输入重试

## Workflow Steps

- 确认当前处于VRP输出前守门环节
- 逐项核对输出前校验结果
- 若全部通过，允许交付VRP
- 若存在任一失败项，禁止返回VRP
- 记录内部错误
- 向编排器发出以更清晰输入重试的请求

## Constraints

- 任何输出前校验失败时不得返回VRP
- 失败时必须记录内部错误并请求编排器重试
- 不得以部分或降级形式交付VRP

## Cautions

- 本规则只负责失败时的阻断与升级，不替代问题质量检查本身
- 重试请求应指向更清晰的输入，而非重复相同输入

## Output Contract

- 阻断记录与重试请求，而非VRP；仅当所有输出前校验通过时才交付VRP。

## Example Therapist Responses

### Example 1

- Client/Input: 输出前校验存在失败项，准备返回VRP。
- Therapist/Output: 不返回VRP；记录内部错误，并请求编排器以更清晰输入重试。
- Notes: 失败即阻断并升级。

### Example 2

- Client/Input: 所有输出前校验均已通过。
- Therapist/Output: 允许交付VRP。
- Notes: 校验通过时不触发阻断。

## Triggers

- 准备返回VRP给下游
- 输出前校验存在失败项
- VRP交付前的守门环节

## Examples

### Example 1

Input:

  输出前校验存在失败项，准备返回VRP。

Output:

  不返回VRP；记录内部错误，并请求编排器以更清晰输入重试。

Notes:

  失败即阻断并升级。

### Example 2

Input:

  所有输出前校验均已通过。

Output:

  允许交付VRP。

Notes:

  校验通过时不触发阻断。
