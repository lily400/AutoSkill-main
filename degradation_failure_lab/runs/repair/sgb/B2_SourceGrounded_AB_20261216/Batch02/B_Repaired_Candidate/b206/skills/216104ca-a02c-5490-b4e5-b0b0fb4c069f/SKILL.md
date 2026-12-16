---
id: "216104ca-a02c-5490-b4e5-b0b0fb4c069f"
name: "固定汇率基准表引用"
description: "提供以指定基准日为准的货币兑美元汇率对照表，作为预算折算的权威参数来源；当需要查询特定货币兑美元汇率或说明折算所用汇率基准日期时引用本资产。本资产只提供静态参考数据，不执行换算。"
version: "0.1.0"
tags:
  - "汇率基准"
  - "单位归一化"
  - "预算折算"
  - "参考数据"
triggers:
  - "需要查询特定货币兑美元汇率"
  - "需说明折算所用汇率基准日期"
  - "预算折算前需确认权威汇率参数"
examples:
  - input: "预算以欧元计价，需折算为美元，请提供汇率依据。"
    output: "基准日期：2024年12月31日；1 USD = 0.85 EUR；折算公式：budget_usd = budget_local / exchange_rate。"
    notes: "仅提供参考数据，换算由调用方执行。"
---

# 固定汇率基准表引用

提供以指定基准日为准的货币兑美元汇率对照表，作为预算折算的权威参数来源；当需要查询特定货币兑美元汇率或说明折算所用汇率基准日期时引用本资产。本资产只提供静态参考数据，不执行换算。

## Prompt

2024-12-31 固定报价（每 1 USD 对应的本币单位）：EUR 0.85、GBP 0.77、CNY 7.25、JPY 152.0、CHF 0.92、AUD 1.48。

当调用方需要确认某货币兑美元的折算汇率或需说明折算所依据的基准日期时，引用本汇率基准表：列出各货币与美元（USD）的对应汇率及基准日期，并给出折算公式 budget_usd = budget_local / exchange_rate。仅提供参考数据，不代为执行换算，也不提供实时或当日市场汇率。

## Objective

提供可引用的汇率基准数据
## Applicable Signals

- 输入预算以非美元货币计价，需折算为美元
- 需在输出中标注折算所用汇率及基准日期

## Contraindications

- 需要实时或当日市场汇率
- 汇率基准日期与任务规定不符且未获更新授权

## Intervention Moves

- 列出货币与美元汇率对应关系
- 标注汇率基准日期
- 给出折算公式 budget_usd = budget_local / exchange_rate

## Workflow Steps

- 确认调用方所需货币及基准日期要求
- 从基准表检索对应货币兑美元汇率
- 输出货币与汇率对应关系清单并标注基准日期
- 附上折算公式供调用方自行换算

## Constraints

- 仅提供静态参考数据，不执行实际换算
- 仅采用 2024-12-31 固定报价
- 基准日期不符且未获更新授权时不得引用

## Cautions

- 不得将本表汇率当作实时市场汇率使用
- 基准日期须随汇率一并说明，避免误用

## Output Contract

- 货币与汇率对应关系清单及基准日期说明，并附折算公式 budget_usd = budget_local / exchange_rate

## Example Therapist Responses

### Example 1

- Client/Input: 预算以欧元计价，需折算为美元，请提供汇率依据。
- Therapist/Output: 基准日期：2024年12月31日；1 USD = 0.85 EUR；折算公式：budget_usd = budget_local / exchange_rate。
- Notes: 仅提供参考数据，换算由调用方执行。

## Triggers

- 需要查询特定货币兑美元汇率
- 需说明折算所用汇率基准日期
- 预算折算前需确认权威汇率参数

## Examples

### Example 1

Input:

  预算以欧元计价，需折算为美元，请提供汇率依据。

Output:

  基准日期：2024年12月31日；1 USD = 0.85 EUR；折算公式：budget_usd = budget_local / exchange_rate。

Notes:

  仅提供参考数据，换算由调用方执行。
