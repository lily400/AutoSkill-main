---
id: "f2e5682f-f113-579c-b441-166732598fe6"
name: "运行可行性约束校验"
description: "将预测运行指标与已验证的安全上限（流量、饱和度、滑坡风险）逐项比对，判定方案是否可行并输出违规代码清单。适用于在行动决策前确认运行约束是否被突破的场景。"
version: "0.1.0"
tags:
  - "可行性校验"
  - "阈值约束"
  - "违规标记"
  - "决策前评估"
triggers:
  - "存在预测峰值指标与已验证安全上限"
  - "需在行动前确认是否突破运行约束"
  - "需要输出可行性状态与违规代码"
examples:
  - input: "预测峰值流量 2890 m³/s；已验证最大安全流量 2750 m³/s；违规代码 FLOW_OVER_MAX、SLOPE_MARGIN_LOW"
    output: "status = infeasible；critical_violation = true；违规代码：FLOW_OVER_MAX, SLOPE_MARGIN_LOW"
    notes: "预测值超过已验证上限即判定不可行"
---

# 运行可行性约束校验

将预测运行指标与已验证的安全上限（流量、饱和度、滑坡风险）逐项比对，判定方案是否可行并输出违规代码清单。适用于在行动决策前确认运行约束是否被突破的场景。

## Prompt

接收预测运行指标与已验证安全上限，逐项比对阈值：若任一指标超过对应上限，则判定为不可行并记录相应违规代码；若存在关键违规，标记 critical_violation = true。输出可行性状态与违规代码清单，不进行概率解释或不确定性量化。

## Objective

依据已验证运行上限判定可行性并标记关键违规
## Applicable Signals

- 提供了预测峰值指标（如峰值流量）
- 提供了已验证的安全上限（如最大安全流量、最大安全饱和度、最大安全滑坡风险）
- 决策前需要确认运行约束是否被突破

## Contraindications

- 缺少已验证的安全上限阈值
- 仅需概率解释而无需可行性判定

## Intervention Moves

- 逐项比对预测指标与对应安全上限
- 对越界项分配违规代码
- 汇总可行性状态并标记关键违规

## Workflow Steps

- 收集预测运行指标与已验证安全上限
- 逐项比对：预测值是否超过对应上限
- 对每个越界项记录违规代码（如流量超限、坡度余量不足）
- 若存在关键违规，标记 critical_violation = true
- 输出可行性状态（可行/不可行）及违规代码清单

## Constraints

- 仅使用已验证的安全上限作为判定阈值
- 不将本技能用于概率解释或不确定性量化
- 缺少阈值时不得臆造上限

## Cautions

- 可行性判定独立于不确定性量化，二者结果需分别呈现
- 违规代码需与具体越界指标一一对应

## Output Contract

- 可行性状态（可行/不可行）及违规代码清单，必要时附带 critical_violation 标记

## Example Therapist Responses

### Example 1

- Client/Input: 预测峰值流量 2890 m³/s；已验证最大安全流量 2750 m³/s；违规代码 FLOW_OVER_MAX、SLOPE_MARGIN_LOW
- Therapist/Output: status = infeasible；critical_violation = true；违规代码：FLOW_OVER_MAX, SLOPE_MARGIN_LOW
- Notes: 预测值超过已验证上限即判定不可行

## Triggers

- 存在预测峰值指标与已验证安全上限
- 需在行动前确认是否突破运行约束
- 需要输出可行性状态与违规代码

## Examples

### Example 1

Input:

  预测峰值流量 2890 m³/s；已验证最大安全流量 2750 m³/s；违规代码 FLOW_OVER_MAX、SLOPE_MARGIN_LOW

Output:

  status = infeasible；critical_violation = true；违规代码：FLOW_OVER_MAX, SLOPE_MARGIN_LOW

Notes:

  预测值超过已验证上限即判定不可行
