---
id: "06686f3f-9b88-5544-9b79-ec3dc2f8cc52"
name: "硬约束违规判定与失败标记"
description: "对已完成解析与单位归一化的航空运行需求逐条校验硬性运行约束；任一硬约束被违反即标记 status = HARD_FAIL 并记录具体违规条目，用于需求可行性验证阶段给出阻断性通过/失败结论。"
version: "0.1.0"
tags:
  - "航空需求"
  - "可行性校验"
  - "硬约束"
  - "HARD_FAIL"
triggers:
  - "需要对一组运行需求给出通过或失败结论"
  - "存在明确的硬性运行约束需要逐条核对"
examples:
  - input: "一组已完成解析与单位归一化的运行需求，其中某项硬约束取值超出允许范围"
    output: "status = HARD_FAIL；违规条目：<具体硬约束名称及违反情况>"
    notes: "仅硬约束违反触发；软约束问题应输出 SOFT_WARNING"
---

# 硬约束违规判定与失败标记

对已完成解析与单位归一化的航空运行需求逐条校验硬性运行约束；任一硬约束被违反即标记 status = HARD_FAIL 并记录具体违规条目，用于需求可行性验证阶段给出阻断性通过/失败结论。

## Prompt

在需求已完成解析与单位归一化后，逐条核对硬性运行约束。若任一硬约束被违反，输出 status = HARD_FAIL，并逐项记录具体违规内容；若仅涉及软约束问题（如 TPAX > PPAX、预算显著偏低、周转时间 <25 分钟、座椅间距 <28"），不要使用本技能，应走软约束警告逻辑（SOFT_WARNING）。

## Objective

确保硬约束违规被明确识别并阻断需求通过
## Applicable Signals

- 需求已解析并完成单位归一化
- 待校验需求包含硬性运行约束条目
- 需要给出阻断性通过/失败判定

## Contraindications

- 仅需评估软性偏好或舒适度问题
- 需求尚未完成解析与单位归一化

## Intervention Moves

- 逐条比对硬约束与需求取值
- 任一硬约束违反即置 status = HARD_FAIL
- 记录每一条具体违规项

## Workflow Steps

- 确认需求已完成解析与单位归一化
- 逐条核对硬性运行约束
- 若存在违反，置 status = HARD_FAIL 并记录具体违规条目
- 输出带违规明细的校验结论

## Constraints

- 硬约束违反必须阻断通过，不得降级为警告
- 违规记录须具体到条目，不可笼统表述

## Cautions

- 软约束问题（如 TPAX > PPAX、预算显著偏低、周转时间 <25 分钟、座椅间距 <28"）属于 SOFT_WARNING 范畴，不应触发 HARD_FAIL

## Output Contract

- 带 HARD_FAIL 状态及具体违规条目的校验结论

## Example Therapist Responses

### Example 1

- Client/Input: 一组已完成解析与单位归一化的运行需求，其中某项硬约束取值超出允许范围
- Therapist/Output: status = HARD_FAIL；违规条目：<具体硬约束名称及违反情况>
- Notes: 仅硬约束违反触发；软约束问题应输出 SOFT_WARNING

## Triggers

- 需要对一组运行需求给出通过或失败结论
- 存在明确的硬性运行约束需要逐条核对

## Examples

### Example 1

Input:

  一组已完成解析与单位归一化的运行需求，其中某项硬约束取值超出允许范围

Output:

  status = HARD_FAIL；违规条目：<具体硬约束名称及违反情况>

Notes:

  仅硬约束违反触发；软约束问题应输出 SOFT_WARNING
