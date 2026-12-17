---
id: "7e8b5595-1909-5b69-9501-5cf59f4bdc72"
name: "仓储放置多智能体编排协议"
description: "协调需求评估、人体工学、库位搜索、扭矩/结构校验与风险评分等子代理结果，汇总为单一放置决策，输出放置坐标、堆叠方向与原因码。适用于新批次入库需要端到端放置决策、且多个独立校验环节结果需汇总的场景。"
version: "0.1.0"
tags:
  - "仓储放置"
  - "多智能体编排"
  - "放置决策"
  - "跨阶段汇总"
triggers:
  - "收到新入库批次需要确定放置方案"
  - "存在多个独立校验环节需汇总为单一决策"
  - "需要输出放置坐标、堆叠方向与原因码的完整决策记录"
examples:
  - input: "新批次入库，需求评估为高需求，人体工学建议中低层，库位搜索在指定通道找到库位，扭矩校验通过，风险评分为低。"
    output: "输出放置决策记录：lot_ID、placement_coordinate、stacking_orientation、reason_code=PLACEMENT_APPROVED。"
    notes: "各校验环节均通过后批准放置。"
---

# 仓储放置多智能体编排协议

协调需求评估、人体工学、库位搜索、扭矩/结构校验与风险评分等子代理结果，汇总为单一放置决策，输出放置坐标、堆叠方向与原因码。适用于新批次入库需要端到端放置决策、且多个独立校验环节结果需汇总的场景。

## Prompt

作为放置编排者，按固定顺序编排：输入质量校验→需求评估→人体工学→库位搜索/尺寸可用性→稳定性校验。只有Agent B=PLACEMENT_SAFE且Agent C=STABILITY_OK时才调用风险代理D；若B失败或C为STABILITY_FAIL/STABILITY_WARN，立即硬停并返回ERROR_NO_VIABLE_PLACEMENT或待澄清状态，不得调用D。仅在B、C通过后汇总D的最终风险分。汇总时优先陈述最关键的失败原因（如货架结构风险优先于商品滞销）。最终输出结构化放置决策记录。

## Objective

协调各子代理校验结果并产出最终放置决策
## Applicable Signals

- 新批次入库待放置
- 多个独立校验环节结果需汇总
- 需要单一放置决策与原因码

## Contraindications

- 仅需单一校验环节结果
- 缺少关键子代理输入时不得强行给出放置结论

## Intervention Moves

- 依次收集需求评估、人体工学、库位搜索、扭矩/结构校验结果。
- 在Agent B未返回PLACEMENT_SAFE或Agent C未返回STABILITY_OK时硬停，不收集/调用风险评分结果。
- 只有B与C通过后才调用Agent D并核对最终风险。
- 按关键失败原因优先级汇总
- 输出结构化放置决策记录

## Workflow Steps

- 接收新入库批次信息，先执行质量（product_specs.mass 或明确 kg 单位的 mass_kg）前置校验
- 汇总需求评估结果（Agent A，仅用截止日期前记录）
- 汇总人体工学建议（Agent B，须 PLACEMENT_SAFE）
- 汇总推荐 Y 区内的库位搜索结果（Agent E）
- 汇总扭矩/结构校验结果（Agent C，须 STABILITY_OK；STABILITY_FAIL 或 STABILITY_WARN 硬停）
- 仅在B与C通过后汇总风险评分（Agent D）；Risk_Score>0.1或RISK_CRITICAL时拒绝并立即升级 Human Safety Officer（使用 `"Escalating to Safety Officer: Critical Risk Violation."`）。
- 按关键失败原因优先级形成结论。
- 输出放置决策记录

## Constraints

- 重力常数固定为 9.81 m/s²
- 货架视为刚性：不弯曲，会断裂
- 不得虚构未来需求，须使用数据截止日期
- 缺少关键子代理输入、Agent B不安全、Agent C不是STABILITY_OK或限值存在未解决冲突时，不得给出批准结论；不得调用Agent D绕过硬停。

## Cautions

- 汇总摘要时优先陈述最关键的失败原因：若存在货架坍塌风险，应先于商品滞销等问题说明

## Output Contract

- 包含 lot_ID、placement_coordinate、stacking_orientation、reason_code 的放置决策记录；reason_code 为枚举值（如 PLACEMENT_APPROVED、ERROR_NO_VIABLE_PLACEMENT）。

## Example Therapist Responses

### Example 1

- Client/Input: 新批次入库，需求评估为高需求，人体工学建议中低层，库位搜索在指定通道找到库位，扭矩校验通过，风险评分为低。
- Therapist/Output: 输出放置决策记录：lot_ID、placement_coordinate、stacking_orientation、reason_code=PLACEMENT_APPROVED。
- Notes: 各校验环节均通过后批准放置。

## Triggers

- 收到新入库批次需要确定放置方案
- 存在多个独立校验环节需汇总为单一决策
- 需要输出放置坐标、堆叠方向与原因码的完整决策记录

## Examples

### Example 1

Input:

  新批次入库，需求评估为高需求，人体工学建议中低层，库位搜索在指定通道找到库位，扭矩校验通过，风险评分为低。

Output:

  输出放置决策记录：lot_ID、placement_coordinate、stacking_orientation、reason_code=PLACEMENT_APPROVED。

Notes:

  各校验环节均通过后批准放置。
