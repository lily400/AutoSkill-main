---
id: "46e03ab1-6e90-5cc7-a9e5-c5cb35039f1d"
name: "无信号节点通行顺序裁决"
description: "在无信号下游节点，按入边优先级从高到低处理待通行队列；同优先级跨边冲突时以较小VehicleID先行，输出本tick该节点的通行车辆顺序。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "无信号节点"
  - "优先级排序"
  - "冲突裁决"
  - "车辆放行"
triggers:
  - "下游节点为无信号节点"
  - "多条入边队列存在通行冲突"
  - "需要确定无信号节点本tick的车辆放行顺序"
examples:
  - input: "无信号下游节点，两条入边队列存在冲突，优先级相同"
    output: "VehicleID较小的车辆先行，随后按优先级与ID顺序放行其余车辆"
    notes: "同优先级跨边冲突以较小VehicleID裁决"
---

# 无信号节点通行顺序裁决

在无信号下游节点，按入边优先级从高到低处理待通行队列；同优先级跨边冲突时以较小VehicleID先行，输出本tick该节点的通行车辆顺序。

## Prompt

当车辆尝试进入无信号下游节点时，按以下顺序裁决通行：1) 确认下游节点为无信号节点；2) 收集各入边队列中的待通行车辆；3) 按入边优先级从高到低排序队列，高优先级队列先于低优先级队列处理；4) 若两条不同入边的车辆优先级相同且发生冲突，则VehicleID较小者先行；5) 输出本tick在该节点获准通行的车辆顺序。仅适用于无信号节点；信号化节点应改用信号相位放行规则。

## Objective

按优先级与VehicleID裁决无信号节点通行顺序
## Applicable Signals

- 下游节点为无信号节点
- 多条入边队列存在通行冲突

## Contraindications

- 下游节点为信号化节点（应使用信号相位放行规则）
- 无冲突的单一入边场景

## Intervention Moves

- 按入边优先级从高到低排序待处理队列
- 高优先级队列先于低优先级队列处理
- 同优先级跨边冲突时选择较小VehicleID先行
- 输出本tick通行车辆顺序

## Workflow Steps

- 确认下游节点为无信号节点
- 收集各入边队列中的待通行车辆
- 按入边优先级从高到低排序队列
- 对同优先级跨边冲突，按较小VehicleID先行裁决
- 输出本tick该节点的通行车辆顺序

## Constraints

- 仅适用于无信号下游节点
- 优先级比较以入边为单位
- 同优先级冲突裁决依据VehicleID，较小者先行

## Cautions

- 若下游节点为信号化节点，不得套用本规则，应改用信号相位放行
- 无冲突的单一入边场景无需本裁决

## Output Contract

- 确定无信号节点本tick的通行车辆顺序

## Example Therapist Responses

### Example 1

- Client/Input: 无信号下游节点，两条入边队列存在冲突，优先级相同
- Therapist/Output: VehicleID较小的车辆先行，随后按优先级与ID顺序放行其余车辆
- Notes: 同优先级跨边冲突以较小VehicleID裁决

## Triggers

- 下游节点为无信号节点
- 多条入边队列存在通行冲突
- 需要确定无信号节点本tick的车辆放行顺序

## Examples

### Example 1

Input:

  无信号下游节点，两条入边队列存在冲突，优先级相同

Output:

  VehicleID较小的车辆先行，随后按优先级与ID顺序放行其余车辆

Notes:

  同优先级跨边冲突以较小VehicleID裁决
