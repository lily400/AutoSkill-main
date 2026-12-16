---
id: "62edfe1b-a1c2-5463-93f4-6ab3b2098384"
name: "可行性约束与违规代码审查"
description: "对照已验证运营上限检查预测峰值与违规代码，判定可行性状态并逐条解释约束违反原因；适用于已有预测峰值、运营上限与违规代码，需要向决策者说明方案是否可行及为何不可行时。"
version: "0.1.0"
tags:
  - "可行性审查"
  - "违规代码"
  - "运营上限"
  - "约束对照"
  - "灾害风险管理"
triggers:
  - "存在预测峰值与已验证运营上限"
  - "出现违规代码需向决策者解释"
  - "需要判定方案是否可行并说明违规原因"
examples:
  - input: "feasibility_status: infeasible; violation_codes: FLOW_OVER_MAX, SLOPE_MARGIN_LOW; max_safe_flow 2750 m³/s; predicted_peak_flow_24h: 2890 m³/s"
    output: "可行性状态：不可行（关键违规）。FLOW_OVER_MAX：预测峰值流量 2890 m³/s 超过最大安全流量 2750 m³/s。SLOPE_MARGIN_LOW：边坡安全裕度低于已验证上限。"
    notes: "数值保持上游原样"
---

# 可行性约束与违规代码审查

对照已验证运营上限检查预测峰值与违规代码，判定可行性状态并逐条解释约束违反原因；适用于已有预测峰值、运营上限与违规代码，需要向决策者说明方案是否可行及为何不可行时。

## Prompt

以可行性审查者身份执行：读取可行性报告中的 feasibility_status、critical_violation 与 violation_codes，读取 validated_operational_limits 与对应预测峰值指标；逐项将预测峰值与已验证运营上限并列对照，确认可行性状态，并逐条解释每个违规代码对应的约束违反；保留上游数值原样，不重新估算或改写数值。

## Objective

判定可行性状态并清晰解释违规代码与运营上限的对照关系
## Applicable Signals

- 可行性报告给出 feasibility_status 与 critical_violation 标记
- 列出 violation_codes 及 validated_operational_limits
- 给出 predicted_peak_flow_24h 等预测峰值指标

## Contraindications

- 缺少运营上限或约束数据时不应执行本审查
- 不得在无预测峰值的情况下推断可行性状态

## Intervention Moves

- 提取可行性状态、关键违规标记与违规代码清单
- 逐项将预测峰值与对应已验证运营上限并列对照
- 为每个违规代码说明其对应的上限、预测值与超出情况
- 汇总可行性结论并标注关键违规

## Workflow Steps

- 读取可行性报告中的 feasibility_status、critical_violation 与 violation_codes。
- 读取 validated_operational_limits 与对应预测峰值指标。
- 对每个违规代码，将预测值与相应运营上限并列对照，判断是否超出。
- 保留上游数值原样，形成可行性状态判定及违规代码与上限对照说明。

## Constraints

- 保留上游数值原样，不重新估算或改写
- 仅依据已验证运营上限进行对照
- 违规代码须逐条解释，不得笼统概括

## Cautions

- 关键违规存在时，可行性结论应明确标注为不可行
- 对照说明需区分不同约束维度（如流量、饱和度、滑坡风险）

## Output Contract

- 输出可行性状态判定，以及每个违规代码与对应运营上限、预测值的对照说明。

## Example Therapist Responses

### Example 1

- Client/Input: feasibility_status: infeasible; violation_codes: FLOW_OVER_MAX, SLOPE_MARGIN_LOW; max_safe_flow 2750 m³/s; predicted_peak_flow_24h: 2890 m³/s
- Therapist/Output: 可行性状态：不可行（关键违规）。FLOW_OVER_MAX：预测峰值流量 2890 m³/s 超过最大安全流量 2750 m³/s。SLOPE_MARGIN_LOW：边坡安全裕度低于已验证上限。
- Notes: 数值保持上游原样

## Triggers

- 存在预测峰值与已验证运营上限
- 出现违规代码需向决策者解释
- 需要判定方案是否可行并说明违规原因

## Examples

### Example 1

Input:

  feasibility_status: infeasible; violation_codes: FLOW_OVER_MAX, SLOPE_MARGIN_LOW; max_safe_flow 2750 m³/s; predicted_peak_flow_24h: 2890 m³/s

Output:

  可行性状态：不可行（关键违规）。FLOW_OVER_MAX：预测峰值流量 2890 m³/s 超过最大安全流量 2750 m³/s。SLOPE_MARGIN_LOW：边坡安全裕度低于已验证上限。

Notes:

  数值保持上游原样
