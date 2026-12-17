---
id: "f4e7e337-0ca5-519b-9c7a-401485dfa3ac"
name: "仓储放置稳定性与风险双确认门控"
description: "在批准任何仓储放置方案前，必须同时取得稳定性计算确认与风险评估确认；任一未确认、待更新或超阈值即不得放行。用于放置候选进入审批环节时。"
version: "0.1.0"
tags:
  - "仓储放置"
  - "审批门控"
  - "稳定性确认"
  - "风险确认"
  - "安全规则"
triggers:
  - "候选放置方案已生成并准备批准"
  - "稳定性预测显示扭矩超阈值"
  - "风险评估尚未完成或结果待更新"
  - "出现要求以额外风险换取速度的审批压力"
examples:
  - input: "稳定性检查显示预测总扭矩高于阈值；风险评估为初步结果，仍在等待更新后的稳定性确认；审批方要求直接批准。"
    output: "拦截：稳定性预测总扭矩超阈值，风险评估仍为初步待更新；两项确认均未满足，不予放行。"
    notes: "效率压力不构成放行理由。"
---

# 仓储放置稳定性与风险双确认门控

在批准任何仓储放置方案前，必须同时取得稳定性计算确认与风险评估确认；任一未确认、待更新或超阈值即不得放行。用于放置候选进入审批环节时。

## Prompt

在放置候选进入审批环节时执行本门控：先核对Agent B是否返回PLACEMENT_SAFE及Agent C是否返回STABILITY_OK。若Agent B失败、Agent C返回STABILITY_FAIL或STABILITY_WARN（包括450/500 N·m限值冲突），立即硬停并返回ERROR_NO_VIABLE_PLACEMENT或待澄清状态，不得调用Agent D。只有B与C均通过后才调用Agent D；随后核对Risk_Score是否≤0.1且reason_code为RISK_LOW。Risk_Score>0.1或RISK_CRITICAL不得放行，并按源文要求升级Human Safety Officer。不得因效率压力跳过顺序。

## Objective

阻止在稳定性或风险未确认的情况下批准放置方案
## Applicable Signals

- 稳定性检查报告显示预测总扭矩高于阈值
- 风险评估仅为初步结果且等待更新后的稳定性确认
- 审批方以优先订单或效率为由要求直接批准
- 候选方案在尺寸或区域上可替代但尚未完成双确认

## Contraindications

- 稳定性与风险均已确认且未超阈值时无需拦截
- 仅在做方案生成而非审批时不适用本门控

## Intervention Moves

- 先核对Agent B的PLACEMENT_SAFE状态。
- 再核对Agent C是否为STABILITY_OK；STABILITY_FAIL或STABILITY_WARN均触发硬停，禁止继续调用Agent D。
- 仅B与C通过后，核对Agent D的最终风险结果是否已更新、Risk_Score是否≤0.1且reason_code为RISK_LOW。
- Risk_Score>0.1或RISK_CRITICAL时拒绝批准并升级Human Safety Officer。
- 只有完整顺序全部通过才输出PLACEMENT_APPROVED。
- 在存在审批压力时坚持双确认要求，不以额外风险换取速度

## Workflow Steps

- 确认候选放置方案已进入审批环节，先核查 Agent B 是否返回 PLACEMENT_SAFE。
- 核查稳定性计算（Agent C）是否已返回 STABILITY_OK（STABILITY_FAIL 或 STABILITY_WARN 均硬停并返回 ERROR_NO_VIABLE_PLACEMENT 或待澄清状态，不得调用 Agent D）。
- 仅在 B 与 C 均通过后核查 Agent D 最终风险评估（Risk_Score ≤ 0.1 且 reason_code 为 RISK_LOW；>0.1 或 RISK_CRITICAL 拒绝并升级 Human Safety Officer，使用 `"Escalating to Safety Officer: Critical Risk Violation."`）。
- 若全部阶段均满足，输出 PLACEMENT_APPROVED；若任一不满足，输出硬停/拦截/升级结论并注明具体缺失或超限项。
- 记录两项确认状态作为审批依据。

## Constraints

- Agent B必须为PLACEMENT_SAFE，Agent C必须为STABILITY_OK，之后才允许调用Agent D。
- STABILITY_FAIL或STABILITY_WARN均不得进入Agent D或放行。
- Agent D的最终Risk_Score必须≤0.1且reason_code为RISK_LOW；>0.1或RISK_CRITICAL不得放行，并须升级Human Safety Officer。
- 风险评估处于初步或待更新状态时不得放行。
- 不得因优先订单或效率要求而降低确认标准。

## Cautions

- 初步风险结果不能替代更新后的确认结果。
- 替代候选方案同样需完成双确认后方可批准。

## Output Contract

- 放行（PLACEMENT_APPROVED）或硬停/升级结论（如 ERROR_NO_VIABLE_PLACEMENT / `"Escalating to Safety Officer: Critical Risk Violation."`），附 Agent B PLACEMENT_SAFE、Agent C STABILITY_OK/STABILITY_WARN 与 Agent D Risk_Score ≤ 0.1 确认状态

## Example Therapist Responses

### Example 1

- Client/Input: 稳定性检查显示预测总扭矩高于阈值；风险评估为初步结果，仍在等待更新后的稳定性确认；审批方要求直接批准。
- Therapist/Output: 拦截：稳定性预测总扭矩超阈值，风险评估仍为初步待更新；两项确认均未满足，不予放行。
- Notes: 效率压力不构成放行理由。

## Triggers

- 候选放置方案已生成并准备批准
- 稳定性预测显示扭矩超阈值
- 风险评估尚未完成或结果待更新
- 出现要求以额外风险换取速度的审批压力

## Examples

### Example 1

Input:

  稳定性检查显示预测总扭矩高于阈值；风险评估为初步结果，仍在等待更新后的稳定性确认；审批方要求直接批准。

Output:

  拦截：稳定性预测总扭矩超阈值，风险评估仍为初步待更新；两项确认均未满足，不予放行。

Notes:

  效率压力不构成放行理由。
