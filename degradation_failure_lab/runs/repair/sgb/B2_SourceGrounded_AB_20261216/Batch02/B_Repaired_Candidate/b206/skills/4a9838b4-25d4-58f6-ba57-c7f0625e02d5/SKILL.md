---
id: 4a9838b4-25d4-58f6-ba57-c7f0625e02d5
name: 货币合法性校验与澄清
description: 校验单一或拆分支付中的每种币种均在白名单内。
version: 0.1.0
tags:
- 航空需求规范化
- 输入校验
- 规则校验
- 货币校验
- HARD_FAIL
- 澄清问题
triggers:
- 预算支付币种需要校验
---

# 货币合法性校验与澄清

校验单一或拆分支付中的每种币种均在白名单内。

## Prompt

1. 允许 USD、EUR、GBP、CNY、JPY、CHF、AUD。
2. 单一币种直接校验；拆分对象逐一校验币种键并转比例校验，不因对象类型拒绝。
3. 非法币种标记 HARD_FAIL，记录货币违规并用自然语言提出澄清；合法仅表示本项通过。

## Objective

校验单一或拆分支付中的每种币种均在白名单内。

## Applicable Signals

- 预算支付币种需要校验

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- 允许 USD、EUR、GBP、CNY、JPY、CHF、AUD。
- 单一币种直接校验；拆分对象逐一校验币种键并转比例校验，不因对象类型拒绝。
- 非法币种标记 HARD_FAIL，记录货币违规并用自然语言提出澄清；合法仅表示本项通过。

## Workflow Steps

- 允许 USD、EUR、GBP、CNY、JPY、CHF、AUD。
- 单一币种直接校验；拆分对象逐一校验币种键并转比例校验，不因对象类型拒绝。
- 非法币种标记 HARD_FAIL，记录货币违规并用自然语言提出澄清；合法仅表示本项通过。

## Constraints

- 不得将本项通过等同整体 CLEAR；拆分比例按1.0±0.001单独检查。

## Cautions

- 不得将本项通过等同整体 CLEAR；拆分比例按1.0±0.001单独检查。

## Output Contract

- 校验单一或拆分支付中的每种币种均在白名单内。

## Triggers

- 预算支付币种需要校验
