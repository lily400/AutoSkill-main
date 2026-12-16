---
id: 33364f9b-5444-5ed6-8027-be0889a25b0e
name: 必填参数缺失硬失败与澄清问题生成
description: 按关键与非关键参数区分缺失处理。
version: 0.1.0
tags:
- 需求完整性校验
- 缺失参数分级
- 澄清问题生成
- 航空需求规范化
triggers:
- 需求完整性核查发现参数缺失
---

# 必填参数缺失硬失败与澄清问题生成

按关键与非关键参数区分缺失处理。

## Prompt

1. PPAX、required_range、runway_length.primary、budget_usd缺失时 HARD_FAIL，生成自然语言澄清并停止后续验证。
2. 非关键缺失使用 flexible 默认，继续验证；不因正常默认本身自动设置 SOFT_WARNING。
3. 独立软警告或热高原标记按总体状态规则处理。

## Objective

按关键与非关键参数区分缺失处理。

## Applicable Signals

- 需求完整性核查发现参数缺失

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- PPAX、required_range、runway_length.primary、budget_usd缺失时 HARD_FAIL，生成自然语言澄清并停止后续验证。
- 非关键缺失使用 flexible 默认，继续验证；不因正常默认本身自动设置 SOFT_WARNING。
- 独立软警告或热高原标记按总体状态规则处理。

## Workflow Steps

- PPAX、required_range、runway_length.primary、budget_usd缺失时 HARD_FAIL，生成自然语言澄清并停止后续验证。
- 非关键缺失使用 flexible 默认，继续验证；不因正常默认本身自动设置 SOFT_WARNING。
- 独立软警告或热高原标记按总体状态规则处理。

## Constraints

- 不臆造缺失关键值；客户问题不得暴露内部字段名。

## Cautions

- 不臆造缺失关键值；客户问题不得暴露内部字段名。

## Output Contract

- 按关键与非关键参数区分缺失处理。

## Triggers

- 需求完整性核查发现参数缺失
