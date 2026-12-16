---
id: "3ad22943-497f-5945-b6be-ad027e7875dd"
name: "洪水阈值可行性审查与违规标记"
description: "在生成洪水风险解释或决策建议前，将预测峰值流量与经验证运行限值（最大安全流量、堤防余量等结构性限值）逐项比对，判定可行性状态、设置关键违规标记并输出违规代码清单。"
version: "0.1.0"
tags:
  - "可行性审查"
  - "阈值比对"
  - "违规编码"
  - "洪水风险"
  - "安全判定"
triggers:
  - "已有预测峰值流量与最大安全流量等运行限值数据"
  - "需要在风险解释或决策建议前判定方案可行性"
  - "需要输出违规代码与关键违规标记"
examples:
  - input: "预测峰值流量 2890 m³/s，最大安全流量 2750 m³/s，低洼分段堤防余量预计在第二阶段突破。"
    output: "feasibility_status = infeasible；critical_violation = true；违规代码：K-FLOW-EXCEED、K-LEVEE-MARGIN-BREACH。"
    notes: "流量超限与堤防余量突破分别对应独立违规代码。"
---

# 洪水阈值可行性审查与违规标记

在生成洪水风险解释或决策建议前，将预测峰值流量与经验证运行限值（最大安全流量、堤防余量等结构性限值）逐项比对，判定可行性状态、设置关键违规标记并输出违规代码清单。

## Prompt

在生成任何决策建议或风险解释之前，先执行阈值可行性审查：确认经验证运行限值表已校验可用，读取预测峰值流量与各限值指标，逐项比对并记录超出项；判定 feasibility_status（全部满足为可行，任一突破为不可行），若存在突破则设置 critical_violation 为真，并为每项突破分配一一对应的违规代码，输出违规代码清单。限值表版本或适用范围不匹配时不得直接比对；结构性限值（如堤防余量）突破需与流量突破同等对待；不得在未完成可行性审查前输出决策建议。

## Objective

在生成决策建议前识别并标记超出运行限值的不可行情形
## Applicable Signals

- 提供了预测峰值流量数值
- 提供了最大安全流量或其他经验证运行限值
- 存在堤防余量、分段风险等结构性限值指标
- 下游流程即将输出决策建议或风险解释

## Contraindications

- 缺少经验证的运行限值表
- 仅有描述性风险叙述而无阈值数据
- 限值数据未经校验或来源不明

## Intervention Moves

- 读取并确认经验证运行限值表
- 将预测峰值流量与最大安全流量逐项比对
- 检查堤防余量等结构性限值是否被突破
- 判定 feasibility_status 并设置 critical_violation
- 为每项突破分配对应违规代码并汇总清单

## Workflow Steps

- 确认运行限值表已校验并可用
- 提取预测峰值流量与各限值指标
- 逐项比对预测值与限值，记录超出项
- 判定可行性状态：全部满足为可行，任一突破为不可行
- 若存在突破，设置关键违规标记为真
- 为每项突破分配违规代码并输出清单

## Constraints

- 必须使用经验证的运行限值表作为比对基准
- 任一限值被突破即判定为不可行并标记关键违规
- 违规代码须与具体突破项一一对应
- 不得在未完成可行性审查前输出决策建议

## Cautions

- 限值表版本或适用范围不匹配时不得直接比对
- 结构性限值（如堤防余量）突破需与流量突破同等对待
- 可行性结论应明确传递给下游解释流程，避免被弱化

## Output Contract

- 输出可行性状态（feasibility_status）、关键违规标记（critical_violation）与违规代码清单，供风险解释与决策建议流程使用。

## Example Therapist Responses

### Example 1

- Client/Input: 预测峰值流量 2890 m³/s，最大安全流量 2750 m³/s，低洼分段堤防余量预计在第二阶段突破。
- Therapist/Output: feasibility_status = infeasible；critical_violation = true；违规代码：K-FLOW-EXCEED、K-LEVEE-MARGIN-BREACH。
- Notes: 流量超限与堤防余量突破分别对应独立违规代码。

## Triggers

- 已有预测峰值流量与最大安全流量等运行限值数据
- 需要在风险解释或决策建议前判定方案可行性
- 需要输出违规代码与关键违规标记

## Examples

### Example 1

Input:

  预测峰值流量 2890 m³/s，最大安全流量 2750 m³/s，低洼分段堤防余量预计在第二阶段突破。

Output:

  feasibility_status = infeasible；critical_violation = true；违规代码：K-FLOW-EXCEED、K-LEVEE-MARGIN-BREACH。

Notes:

  流量超限与堤防余量突破分别对应独立违规代码。
