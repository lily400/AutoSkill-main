---
id: "b7c622a2-fa06-5fdd-a23c-1a9c494ff6f4"
name: "冲突数据识别与响应"
description: "在航空需求规范化校验阶段，检测需求内部的矛盾信号（如 TPAX 大于 PPAX、预算币种与 payment_currency 不一致、任务类型与航程范围不匹配），并触发对应响应动作。用于需求一致性校验中的冲突检测子步骤。"
version: "0.1.0"
tags:
  - "航空需求"
  - "需求校验"
  - "冲突检测"
  - "一致性校验"
triggers:
  - "需求中出现 TPAX 大于 PPAX 等数量矛盾"
  - "预算币种与 payment_currency 不一致"
  - "任务类型与航程范围明显不匹配"
examples:
  - input: "TPAX = 120，PPAX = 100"
    output: "冲突项：数量矛盾（TPAX > PPAX）；涉及字段 TPAX=120、PPAX=100；响应动作：标记冲突并生成澄清问题。"
    notes: "数量类冲突信号"
  - input: "预算以 EUR 表示，payment_currency = USD"
    output: "冲突项：币种矛盾；涉及字段 预算币种=EUR、payment_currency=USD；响应动作：标记冲突并生成澄清问题。"
    notes: "币种类冲突信号"
  - input: "任务类型 = regional，航程要求 = 5,000nm"
    output: "冲突项：任务类型与航程不匹配；涉及字段 任务类型=regional、航程=5,000nm；响应动作：标记冲突并生成澄清问题。"
    notes: "任务类型与航程冲突信号"
---

# 冲突数据识别与响应

在航空需求规范化校验阶段，检测需求内部的矛盾信号（如 TPAX 大于 PPAX、预算币种与 payment_currency 不一致、任务类型与航程范围不匹配），并触发对应响应动作。用于需求一致性校验中的冲突检测子步骤。

## Prompt

对输入需求逐项扫描冲突信号：数量矛盾（TPAX > PPAX）、币种矛盾（预算币种与 payment_currency 不一致）、任务类型与航程不匹配（如 regional 却要求 5,000nm 级航程）。对每个命中的冲突项记录冲突类型、涉及字段与取值，并给出对应响应动作。仅处理冲突，不处理参数缺失；若未发现冲突则明确报告无冲突。

## Objective

识别需求内部冲突并触发处理响应
## Applicable Signals

- TPAX 大于 PPAX
- 预算币种与 payment_currency 声明不一致
- 任务类型为 regional 但航程要求达 5,000nm 量级

## Contraindications

- 需求内部一致、无矛盾时不应调用
- 仅存在参数缺失而非冲突时应走缺失参数处理流程

## Intervention Moves

- 逐项比对数量类字段（TPAX 与 PPAX）
- 比对预算币种与 payment_currency 字段
- 比对任务类型与航程范围是否匹配
- 为每个冲突项记录冲突类型、涉及字段与取值
- 为每个冲突项指定响应动作

## Workflow Steps

- 扫描数量矛盾：检查 TPAX 是否大于 PPAX
- 扫描币种矛盾：检查预算币种与 payment_currency 是否一致
- 扫描任务类型与航程矛盾：检查任务类型与航程范围是否匹配
- 对每个命中项记录冲突类型、涉及字段与取值
- 为每个冲突项给出对应响应动作
- 汇总冲突项清单；若无冲突则报告无冲突

## Constraints

- 仅处理冲突信号，不将参数缺失当作冲突处理
- 每个冲突项必须同时给出冲突描述与响应动作

## Cautions

- 冲突可能同时涉及多个字段，需逐项独立记录而非合并掩盖
- 任务类型与航程的不匹配需结合具体数值判断，避免误报

## Output Contract

- 冲突项清单，每项包含冲突类型、涉及字段与取值、对应响应动作；无冲突时明确声明无冲突。

## Example Therapist Responses

### Example 1

- Client/Input: TPAX = 120，PPAX = 100
- Therapist/Output: 冲突项：数量矛盾（TPAX > PPAX）；涉及字段 TPAX=120、PPAX=100；响应动作：标记冲突并生成澄清问题。
- Notes: 数量类冲突信号

### Example 2

- Client/Input: 预算以 EUR 表示，payment_currency = USD
- Therapist/Output: 冲突项：币种矛盾；涉及字段 预算币种=EUR、payment_currency=USD；响应动作：标记冲突并生成澄清问题。
- Notes: 币种类冲突信号

### Example 3

- Client/Input: 任务类型 = regional，航程要求 = 5,000nm
- Therapist/Output: 冲突项：任务类型与航程不匹配；涉及字段 任务类型=regional、航程=5,000nm；响应动作：标记冲突并生成澄清问题。
- Notes: 任务类型与航程冲突信号

## Triggers

- 需求中出现 TPAX 大于 PPAX 等数量矛盾
- 预算币种与 payment_currency 不一致
- 任务类型与航程范围明显不匹配

## Examples

### Example 1

Input:

  TPAX = 120，PPAX = 100

Output:

  冲突项：数量矛盾（TPAX > PPAX）；涉及字段 TPAX=120、PPAX=100；响应动作：标记冲突并生成澄清问题。

Notes:

  数量类冲突信号

### Example 2

Input:

  预算以 EUR 表示，payment_currency = USD

Output:

  冲突项：币种矛盾；涉及字段 预算币种=EUR、payment_currency=USD；响应动作：标记冲突并生成澄清问题。

Notes:

  币种类冲突信号

### Example 3

Input:

  任务类型 = regional，航程要求 = 5,000nm

Output:

  冲突项：任务类型与航程不匹配；涉及字段 任务类型=regional、航程=5,000nm；响应动作：标记冲突并生成澄清问题。

Notes:

  任务类型与航程冲突信号
