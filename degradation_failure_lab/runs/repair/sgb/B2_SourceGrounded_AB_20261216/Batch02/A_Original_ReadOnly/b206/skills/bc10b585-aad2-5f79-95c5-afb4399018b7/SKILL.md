---
id: "bc10b585-aad2-5f79-95c5-afb4399018b7"
name: "非USD预算汇率换算与校验"
description: "在需求规范化的单位归一化阶段，将非USD预算按指定基准日汇率换算为USD，保留原始值与换算值，并用除法关系校验换算一致性。适用于需要把预算统一为USD以便后续可行性校验的场景。"
version: "0.1.0"
tags:
  - "货币归一化"
  - "汇率换算"
  - "单位归一化"
  - "数据一致性校验"
  - "VRP"
triggers:
  - "payment_currency 不是 USD"
  - "需要将预算统一为 USD 以便后续可行性校验"
  - "VRP 生成前需要货币归一化"
examples:
  - input: "payment_currency 为非 USD，预算为数值，已提供 Dec 31 2024 汇率"
    output: "VRP 中记录原始币种预算值与 USD 换算值，并通过 converted_value = original_value / exchange_rate 校验"
    notes: "单一币种换算"
  - input: "拆分支付，包含多个币种"
    output: "逐币种换算并分别记录原始值与 USD 换算值，汇总后校验通过"
    notes: "多币种拆分支付"
---

# 非USD预算汇率换算与校验

在需求规范化的单位归一化阶段，将非USD预算按指定基准日汇率换算为USD，保留原始值与换算值，并用除法关系校验换算一致性。适用于需要把预算统一为USD以便后续可行性校验的场景。

## Prompt

当 payment_currency 不是 USD 时，执行以下动作：
1. 确认已提供基准日汇率（如 Dec 31 2024 汇率）与数值型预算；缺失则停止并请求补充。
2. 用基准日汇率将预算换算为 USD。
3. 在 VRP 中同时记录原始值（含原币种）与 USD 换算值。
4. 用 converted_value = original_value / exchange_rate 校验换算结果，确认一致后再交付。
若为多币种拆分支付，逐币种分别换算并分别记录，再汇总。

## Objective

把非USD预算转换为USD并验证换算一致性
## Applicable Signals

- payment_currency 字段存在且非 USD
- 预算为数值且需进入可行性校验
- 已提供基准日汇率

## Contraindications

- 未提供汇率或基准日期
- 预算字段缺失或非数值
- payment_currency 已是 USD（无需换算）

## Intervention Moves

- 按基准日汇率换算预算为 USD
- 在 VRP 中同时保留原始值与换算值
- 用 converted_value = original_value / exchange_rate 校验一致性
- 多币种拆分支付时逐币种换算并分别记录

## Workflow Steps

- 检查 payment_currency 是否为非 USD 且预算为数值
- 确认基准日汇率可用
- 按汇率换算预算为 USD
- 在 VRP 中记录原始值与 USD 换算值
- 用除法关系校验换算结果
- 多币种拆分支付时逐币种换算并汇总

## Constraints

- 必须使用指定基准日汇率
- 原始值与换算值必须同时保留在 VRP 中
- 换算结果必须通过 converted_value = original_value / exchange_rate 校验

## Cautions

- 汇率或基准日期缺失时不得臆造汇率，应请求补充
- 预算非数值或缺失时不得强行换算
- 多币种拆分支付需逐币种处理，避免混算

## Output Contract

- VRP 中同时记录原始值与 USD 换算值，且换算校验通过

## Example Therapist Responses

### Example 1

- Client/Input: payment_currency 为非 USD，预算为数值，已提供 Dec 31 2024 汇率
- Therapist/Output: VRP 中记录原始币种预算值与 USD 换算值，并通过 converted_value = original_value / exchange_rate 校验
- Notes: 单一币种换算

### Example 2

- Client/Input: 拆分支付，包含多个币种
- Therapist/Output: 逐币种换算并分别记录原始值与 USD 换算值，汇总后校验通过
- Notes: 多币种拆分支付

## Triggers

- payment_currency 不是 USD
- 需要将预算统一为 USD 以便后续可行性校验
- VRP 生成前需要货币归一化

## Examples

### Example 1

Input:

  payment_currency 为非 USD，预算为数值，已提供 Dec 31 2024 汇率

Output:

  VRP 中记录原始币种预算值与 USD 换算值，并通过 converted_value = original_value / exchange_rate 校验

Notes:

  单一币种换算

### Example 2

Input:

  拆分支付，包含多个币种

Output:

  逐币种换算并分别记录原始值与 USD 换算值，汇总后校验通过

Notes:

  多币种拆分支付
