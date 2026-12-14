---
id: "021c936a-e764-5efa-93af-d96221fdced8"
name: "行驶中车辆动作合法性约束"
description: "当车辆处于行驶状态（Status=MOVING，位于边上）时，禁止其发起装卸动作，唯一合法动作为 CONTINUE_TRAVEL；用于动作校验阶段的动作合法性过滤与违规拦截。"
version: "0.1.0"
tags:
  - "动作合法性"
  - "状态约束"
  - "行驶中"
  - "装卸禁止"
  - "AFN"
triggers:
  - "车辆状态为 MOVING"
  - "动作列表包含装卸请求"
  - "需要对车辆动作做合法性过滤"
examples:
  - input: "车辆 Status=MOVING，动作请求为 START_UNLOADING(consignmentIDs)"
    output: "拒绝 START_UNLOADING，仅保留 CONTINUE_TRAVEL"
    notes: "行驶中车辆禁止装卸"
---

# 行驶中车辆动作合法性约束

当车辆处于行驶状态（Status=MOVING，位于边上）时，禁止其发起装卸动作，唯一合法动作为 CONTINUE_TRAVEL；用于动作校验阶段的动作合法性过滤与违规拦截。

## Prompt

在动作校验阶段，先读取车辆当前状态（Status）。若车辆 Status=MOVING（位于边上），则拒绝任何 START_LOADING 或 START_UNLOADING 请求，仅保留 CONTINUE_TRAVEL 作为该车辆本 tick 的合法动作；若车辆 Status 非 MOVING（例如位于节点上），则不适用本规则，交由常规动作校验处理。

## Objective

阻止行驶中车辆执行装卸等非法动作，将其合法动作限定为 CONTINUE_TRAVEL
## Applicable Signals

- 车辆 Status=MOVING
- 车辆位于边上
- 动作请求包含 START_LOADING 或 START_UNLOADING

## Contraindications

- 车辆位于节点上且可正常装卸时不适用本规则

## Intervention Moves

- 检查车辆状态是否为 MOVING
- 若为 MOVING 则拒绝装卸请求
- 将合法动作限定为 CONTINUE_TRAVEL

## Workflow Steps

- 读取车辆当前状态（Status）
- 若 Status=MOVING，则过滤掉 START_LOADING 与 START_UNLOADING 请求
- 仅保留 CONTINUE_TRAVEL 作为该车辆本 tick 的合法动作
- 若 Status 非 MOVING，则不应用本规则，交由常规动作校验

## Constraints

- 行驶中车辆不得开始装载或卸载
- 行驶中车辆唯一合法动作为 CONTINUE_TRAVEL

## Cautions

- 本规则仅约束行驶中车辆，不应误用于节点上的车辆

## Output Contract

- 非法动作被拒绝，仅保留 CONTINUE_TRAVEL 作为该车辆本 tick 的合法动作。

## Example Therapist Responses

### Example 1

- Client/Input: 车辆 Status=MOVING，动作请求为 START_UNLOADING(consignmentIDs)
- Therapist/Output: 拒绝 START_UNLOADING，仅保留 CONTINUE_TRAVEL
- Notes: 行驶中车辆禁止装卸

## Triggers

- 车辆状态为 MOVING
- 动作列表包含装卸请求
- 需要对车辆动作做合法性过滤

## Examples

### Example 1

Input:

  车辆 Status=MOVING，动作请求为 START_UNLOADING(consignmentIDs)

Output:

  拒绝 START_UNLOADING，仅保留 CONTINUE_TRAVEL

Notes:

  行驶中车辆禁止装卸
