---
id: "e62d2d13-ecb6-5d17-8beb-11274a9eafc9"
name: "本地货币预算折算为美元"
description: "使用任务指定的固定汇率表将本地货币预算换算为美元，供后续可行性校验与需求包生成使用。当输入预算以非美元货币给出且需统一计价口径时调用。"
version: "0.1.0"
tags:
  - "单位归一化"
  - "汇率换算"
  - "预算"
  - "航空需求规范化"
triggers:
  - "预算字段以 EUR/GBP/CNY/JPY/CHF/AUD 等本地货币给出"
  - "需要统一为美元口径以便比较或校验"
examples:
  - input: "预算 850000 EUR，汇率 1 USD = 0.85 EUR"
    output: "budget_usd = 850000 / 0.85 = 1000000 USD，记录汇率 0.85 EUR/USD"
    notes: "按公式直接折算并保留汇率记录"
---

# 本地货币预算折算为美元

使用任务指定的固定汇率表将本地货币预算换算为美元，供后续可行性校验与需求包生成使用。当输入预算以非美元货币给出且需统一计价口径时调用。

## Prompt

读取预算字段的本地货币金额与货币类型，在固定汇率表中查找对应汇率，按 budget_usd = budget_local / exchange_rate 计算美元金额，并记录所用汇率与基准日期。若货币类型缺失、汇率表中无对应币种，或汇率基准日期与任务要求不一致且未获授权替换，则停止换算并标记为待澄清，不得自行假设汇率。

## Objective

将本地货币预算按指定汇率折算为美元
## Applicable Signals

- 预算字段以非美元本地货币给出
- 下游校验或需求包需要美元计价口径

## Contraindications

- 汇率基准日期与任务要求不一致且未获授权替换
- 预算已为美元
- 货币类型缺失无法确定汇率
- 汇率表中无对应币种

## Intervention Moves

- 识别预算金额与货币类型
- 在固定汇率表中查找对应汇率
- 按 budget_usd = budget_local / exchange_rate 计算
- 记录所用汇率与基准日期

## Workflow Steps

- 读取预算金额与货币类型
- 在固定汇率表中匹配币种汇率
- 执行 budget_usd = budget_local / exchange_rate
- 输出美元金额并附所用汇率记录
- 无法匹配或基准不一致时标记待澄清而非猜测

## Constraints

- 仅使用任务指定的固定汇率表与基准日期
- 不得自行替换或假设汇率
- 换算结果需保留所用汇率以便追溯

## Cautions

- 货币类型缺失时不得默认按美元处理
- 汇率基准日期不一致时需先澄清再换算

## Output Contract

- 以美元表示的预算数值及所用汇率记录（含币种、汇率与基准日期）

## Example Therapist Responses

### Example 1

- Client/Input: 预算 850000 EUR，汇率 1 USD = 0.85 EUR
- Therapist/Output: budget_usd = 850000 / 0.85 = 1000000 USD，记录汇率 0.85 EUR/USD
- Notes: 按公式直接折算并保留汇率记录

## Triggers

- 预算字段以 EUR/GBP/CNY/JPY/CHF/AUD 等本地货币给出
- 需要统一为美元口径以便比较或校验

## Examples

### Example 1

Input:

  预算 850000 EUR，汇率 1 USD = 0.85 EUR

Output:

  budget_usd = 850000 / 0.85 = 1000000 USD，记录汇率 0.85 EUR/USD

Notes:

  按公式直接折算并保留汇率记录
