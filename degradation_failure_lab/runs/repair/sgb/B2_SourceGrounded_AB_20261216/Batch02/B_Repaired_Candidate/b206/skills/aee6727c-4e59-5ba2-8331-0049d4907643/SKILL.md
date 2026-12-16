---
id: aee6727c-4e59-5ba2-8331-0049d4907643
name: 货币与分摊比例校验失败处理
description: 校验商业参数币种白名单及拆分支付比例；允许比例和与1.0相差不超过0.001。
version: 0.1.0
tags:
- 货币校验
- 分摊比例
- 商业参数
- 可行性校验
- 校验失败
triggers:
- 预算支付币种或拆分比例需要校验
examples:
- input: 比例合计0.999
  output: 比例规则通过，保留对象。
- input: 比例合计0.998
  output: HARD_FAIL，记录拆分比例违规。
---

# 货币与分摊比例校验失败处理

校验商业参数币种白名单及拆分支付比例；允许比例和与1.0相差不超过0.001。

## Prompt

1. 校验 USD、EUR、GBP、CNY、JPY、CHF、AUD 白名单；拆分对象逐币种检查。
2. 若币种非法，标记 HARD_FAIL，记录币种违规并生成自然语言澄清。
3. 拆分比例求和；0.999至1.001（含边界）内通过并原样保留对象；超出时 HARD_FAIL，记录 Split payment proportions must sum to 1.0 及当前比例。
4. 不将通过本项等同于整体通过。

## Objective

校验商业参数币种白名单及拆分支付比例；允许比例和与1.0相差不超过0.001。

## Applicable Signals

- 预算支付币种或拆分比例需要校验

## Contraindications

- 不满足本技能所述输入或适用条件时，不得据此作出结论。

## Intervention Moves

- 校验 USD、EUR、GBP、CNY、JPY、CHF、AUD 白名单；拆分对象逐币种检查。
- 若币种非法，标记 HARD_FAIL，记录币种违规并生成自然语言澄清。
- 拆分比例求和；0.999至1.001（含边界）内通过并原样保留对象；超出时 HARD_FAIL，记录 Split payment proportions must sum to 1.0 及当前比例。
- 不将通过本项等同于整体通过。

## Workflow Steps

- 校验 USD、EUR、GBP、CNY、JPY、CHF、AUD 白名单；拆分对象逐币种检查。
- 若币种非法，标记 HARD_FAIL，记录币种违规并生成自然语言澄清。
- 拆分比例求和；0.999至1.001（含边界）内通过并原样保留对象；超出时 HARD_FAIL，记录 Split payment proportions must sum to 1.0 及当前比例。
- 不将通过本项等同于整体通过。

## Constraints

- 不得把允许容差变成精确相等。
- 不自行推导混合币种预算合计公式。

## Cautions

- 不得把允许容差变成精确相等。
- 不自行推导混合币种预算合计公式。

## Output Contract

- 校验商业参数币种白名单及拆分支付比例；允许比例和与1.0相差不超过0.001。

## Triggers

- 预算支付币种或拆分比例需要校验

## Example Therapist Responses

### Example 1

- Client/Input: 比例合计0.999
- Therapist/Output: 比例规则通过，保留对象。

### Example 2

- Client/Input: 比例合计0.998
- Therapist/Output: HARD_FAIL，记录拆分比例违规。

## Examples

### Example 1

Input:

  比例合计0.999

Output:

  比例规则通过，保留对象。

### Example 2

Input:

  比例合计0.998

Output:

  HARD_FAIL，记录拆分比例违规。
