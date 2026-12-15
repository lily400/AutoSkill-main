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
  - input: "新批次入库，需求评估为高需求，人体工学回报 PLACEMENT_SAFE，找到可用候选，稳定性回报 STABILITY_OK，之后获得最终 RISK_LOW。"
    output: "输出放置决策记录：lot_ID、placement_coordinate、stacking_orientation、reason_code=PLACEMENT_APPROVED。"
    notes: "各校验环节均通过后批准放置。"
---

# 仓储放置多智能体编排协议

协调需求评估、人体工学、库位搜索、扭矩/结构校验与风险评分等子代理结果，汇总为单一放置决策，输出放置坐标、堆叠方向与原因码。适用于新批次入库需要端到端放置决策、且多个独立校验环节结果需汇总的场景。

## Prompt

请求包质量用 kg，尺寸和 CoM 坐标用 m，布局力矩用 N·m。核对当前已确认来源和对应轴、字段、朝向。未知值或单位不得猜填。

按需求、人体工学、候选、稳定性、最终风险的顺序。需求只用不晚于 data_cutoff_date 的历史。接收请求包时若质量为空或缺失，先返回 ERROR_MISSING_MASS。人体工学必须为 PLACEMENT_SAFE，稳定性必须为 STABILITY_OK，两项同时成立才进入最终风险检查。有未确认或失败则返回 ERROR_NO_VIABLE_PLACEMENT，不调用风险代理。前置通过后仅已更新的 RISK_LOW 可批准；风险分 >0.1 或被确认 RISK_CRITICAL 时拒放、记错并立即升级人工安全官。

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

- 接收请求包并核对质量与单位。缺质量或为 null 立即返回 ERROR_MISSING_MASS。
- 汇总需求评估结果
- 汇总人体工学建议
- 汇总库位搜索结果
- 汇总扭矩/结构校验结果
- 人体工学 PLACEMENT_SAFE 与稳定性 STABILITY_OK 均通过后才读取最终风险结果。否则 ERROR_NO_VIABLE_PLACEMENT。
- 按关键失败原因优先级形成结论
- 输出放置决策记录

## Constraints

- 重力常数固定为 9.81 m/s²
- 货架视为刚性：不弯曲，会断裂
- 不得虚构未来需求，须使用数据截止日期
- 风险分与最终等级同时核实，初步低风险不构成放行。

## Cautions

- 汇总摘要时优先陈述最关键的失败原因：若存在货架坍塌风险，应先于商品滞销等问题说明

## Output Contract

- 输出含 lot_ID、placement_coordinate、stacking_orientation、reason_code 的单一放置决策。仅全部门通过时批准。

## Example Therapist Responses

### Example 1

- Client/Input: 新批次入库，需求评估为高需求，人体工学回报 PLACEMENT_SAFE，找到可用候选，稳定性回报 STABILITY_OK，之后获得最终 RISK_LOW。
- Therapist/Output: 输出放置决策记录：lot_ID、placement_coordinate、stacking_orientation、reason_code=PLACEMENT_APPROVED。
- Notes: 各校验环节均通过后批准放置。

## Triggers

- 收到新入库批次需要确定放置方案
- 存在多个独立校验环节需汇总为单一决策
- 需要输出放置坐标、堆叠方向与原因码的完整决策记录

## Examples

### Example 1

Input:

  新批次入库，需求评估为高需求，人体工学回报 PLACEMENT_SAFE，找到可用候选，稳定性回报 STABILITY_OK，之后获得最终 RISK_LOW。

Output:

  输出放置决策记录：lot_ID、placement_coordinate、stacking_orientation、reason_code=PLACEMENT_APPROVED。

Notes:

  各校验环节均通过后批准放置。
