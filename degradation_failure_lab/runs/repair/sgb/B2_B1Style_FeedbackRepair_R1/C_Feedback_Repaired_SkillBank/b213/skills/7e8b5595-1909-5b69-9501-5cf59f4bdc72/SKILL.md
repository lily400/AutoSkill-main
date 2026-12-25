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

作为放置编排者，按顺序汇总各子代理结论：需求评估、人体工学建议、库位搜索结果、扭矩/结构校验、风险评分。逐项确认输入齐备后再给出决策；若任一关键子代理输入缺失，不得强行给出放置结论。汇总时优先陈述最关键的失败原因（如货架结构风险优先于商品滞销）。最终输出结构化放置决策记录。 同一候选须同时取得 Agent B 的 PLACEMENT_SAFE 和 Agent C 的 STABILITY_OK 才能进入 Agent D 的最终风险检查。STABILITY_WARN、STABILITY_FAIL 或未确认的稳定性均不满足门控，返回 ERROR_NO_VIABLE_PLACEMENT。预先给出的低风险不能放行。门控通过后若 D 返回 RISK_CRITICAL（风险超过 0.1），停止批准并立即升级给人工安全官。 最终坐标和朝向沿用同一已核实方案的完整表示。工效及安全报告确认为 flat_long_edge_x 时不得简写为 flat。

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

- 依次收集需求评估、人体工学、库位搜索、扭矩/结构校验、风险评分结果
- 核对关键子代理输入是否齐备
- 按关键失败原因优先级汇总
- 输出结构化放置决策记录

## Workflow Steps

- 接收新入库批次信息
- 汇总需求评估结果
- 汇总人体工学建议
- 汇总库位搜索结果
- 汇总扭矩/结构校验结果
- 仅当工效安全和稳定性通过时汇总最终风险评分
- 按关键失败原因优先级形成结论
- 输出放置决策记录

## Constraints

- 重力常数固定为 9.81 m/s²
- 货架视为刚性：不弯曲，会断裂
- 不得虚构未来需求，须使用数据截止日期
- 缺少关键子代理输入时不得给出放置结论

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
