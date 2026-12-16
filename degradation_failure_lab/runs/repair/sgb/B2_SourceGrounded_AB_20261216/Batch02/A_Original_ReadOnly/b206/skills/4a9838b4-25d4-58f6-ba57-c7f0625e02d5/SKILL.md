---
id: "4a9838b4-25d4-58f6-ba57-c7f0625e02d5"
name: "货币合法性校验与澄清"
description: "校验需求中的预算支付货币是否属于允许清单（USD、EUR、GBP、CNY、JPY、CHF、AUD）；不合法时标记 HARD_FAIL，记录硬性违规说明并生成澄清问题。用于航空需求规范化的输入验收与解析阶段。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "输入校验"
  - "规则校验"
  - "货币校验"
  - "HARD_FAIL"
  - "澄清问题"
triggers:
  - "需求中包含预算或支付货币字段"
  - "需要判断支付货币是否在允许清单内"
  - "输入验收与解析阶段需要执行货币规则校验"
examples:
  - input: "预算支付货币为非法币种"
    output: "status = HARD_FAIL；hard_violations: \"payment_currency must be USD, EUR, GBP, CNY, JPY, CHF, or AUD\"；clarification_question: \"Please specify budget in one of the accepted currencies\""
    notes: "非法货币的硬失败与澄清输出"
---

# 货币合法性校验与澄清

校验需求中的预算支付货币是否属于允许清单（USD、EUR、GBP、CNY、JPY、CHF、AUD）；不合法时标记 HARD_FAIL，记录硬性违规说明并生成澄清问题。用于航空需求规范化的输入验收与解析阶段。

## Prompt

在需求规范化流程的输入校验阶段执行单一规则校验：读取需求中的预算支付货币字段，判断其是否属于允许清单 USD、EUR、GBP、CNY、JPY、CHF、AUD。若合法，则通过该规则；若不合法，则输出 status=HARD_FAIL，在 hard_violations 中写明“payment_currency must be USD, EUR, GBP, CNY, JPY, CHF, or AUD”，并生成澄清问题，要求以可接受的货币重新指定预算。仅处理货币枚举校验，不处理支付比例等其他规则。

## Objective

识别非法支付货币并产出硬失败标记与澄清问题
## Applicable Signals

- 需求中出现预算金额及其支付货币
- 货币字段取值需要与允许清单比对

## Contraindications

- 需求中无任何货币或预算信息
- 货币字段已通过上游校验，无需重复校验

## Intervention Moves

- 提取支付货币字段取值
- 与允许清单 USD、EUR、GBP、CNY、JPY、CHF、AUD 逐一比对
- 不合法时置 status=HARD_FAIL
- 在 hard_violations 中写入货币允许清单说明
- 生成要求以可接受货币重新指定预算的澄清问题

## Workflow Steps

- 读取需求中的预算支付货币字段
- 判断该货币是否属于允许清单 USD、EUR、GBP、CNY、JPY、CHF、AUD
- 若合法，则该规则通过，不产生违规记录
- 若不合法，置 status=HARD_FAIL
- 在 hard_violations 中记录“payment_currency must be USD, EUR, GBP, CNY, JPY, CHF, or AUD”
- 生成澄清问题，要求以可接受的货币重新指定预算

## Constraints

- 仅校验货币枚举，不处理支付比例等其他规则
- 允许清单固定为 USD、EUR、GBP、CNY、JPY、CHF、AUD
- 不合法时必须同时产出 hard_violations 与 clarification_question

## Cautions

- 不要将货币校验与拆分支付比例校验混为同一规则
- 澄清问题应明确指向可接受的货币范围，避免含糊表述

## Output Contract

- status=HARD_FAIL 且 hard_violations 与 clarification_question 已填写；合法时该规则通过且不产生违规记录。

## Example Therapist Responses

### Example 1

- Client/Input: 预算支付货币为非法币种
- Therapist/Output: status = HARD_FAIL；hard_violations: "payment_currency must be USD, EUR, GBP, CNY, JPY, CHF, or AUD"；clarification_question: "Please specify budget in one of the accepted currencies"
- Notes: 非法货币的硬失败与澄清输出

## Triggers

- 需求中包含预算或支付货币字段
- 需要判断支付货币是否在允许清单内
- 输入验收与解析阶段需要执行货币规则校验

## Examples

### Example 1

Input:

  预算支付货币为非法币种

Output:

  status = HARD_FAIL；hard_violations: "payment_currency must be USD, EUR, GBP, CNY, JPY, CHF, or AUD"；clarification_question: "Please specify budget in one of the accepted currencies"

Notes:

  非法货币的硬失败与澄清输出
