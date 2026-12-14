---
id: "5027b813-c187-53a4-a2ff-f7bec54d92f0"
name: "行驶中车辆动作约束校验"
description: "当车辆状态为 MOVING 时，校验其本 tick 唯一合法动作为 CONTINUE_TRAVEL，禁止开始装卸货；用于每 tick 生成或校验车辆动作时。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "动作合法性"
  - "状态约束"
  - "AFN"
triggers:
  - "车辆 Status = MOVING"
  - "需要为车辆分配本 tick 动作"
  - "校验已生成的车辆动作是否合法"
examples:
  - input: "车辆 Status = MOVING，拟分配动作 = START_UNLOADING"
    output: "标记为非法动作，纠正为 CONTINUE_TRAVEL"
    notes: "行驶中车辆不得开始装卸"
---

# 行驶中车辆动作约束校验

当车辆状态为 MOVING 时，校验其本 tick 唯一合法动作为 CONTINUE_TRAVEL，禁止开始装卸货；用于每 tick 生成或校验车辆动作时。

## Prompt

在每 tick 为车辆分配或校验动作前，先检查车辆 Status。若 Status = MOVING，则将该车辆本 tick 的合法动作限定为 CONTINUE_TRAVEL，并拒绝任何装卸货类动作；若发现已分配装卸动作，标记为非法动作并纠正为 CONTINUE_TRAVEL。

## Objective

防止对行驶中车辆分配装卸等非法动作
## Applicable Signals

- 车辆 Status = MOVING
- 车辆位于边上且正在行驶
- 本 tick 动作待生成或待校验

## Contraindications

- 车辆处于装卸或停驻状态
- 仅做离线统计不涉及动作分配

## Intervention Moves

- 读取车辆 Status
- 若为 MOVING 则限定动作为 CONTINUE_TRAVEL
- 拦截并标记装卸类非法动作

## Workflow Steps

- 读取车辆当前 Status。
- 若 Status = MOVING，则将该车辆本 tick 唯一合法动作设为 CONTINUE_TRAVEL。
- 拒绝为该车辆分配开始装货或卸货动作。
- 若已分配装卸动作，标记为非法动作并纠正为 CONTINUE_TRAVEL。

## Constraints

- MOVING 状态下不得开始装货或卸货
- MOVING 状态下唯一合法动作为 CONTINUE_TRAVEL

## Cautions

- 仅在车辆处于 MOVING 状态时适用；其他状态不套用此约束

## Output Contract

- 车辆动作被限定为 CONTINUE_TRAVEL，或非法动作被标记并纠正。

## Example Therapist Responses

### Example 1

- Client/Input: 车辆 Status = MOVING，拟分配动作 = START_UNLOADING
- Therapist/Output: 标记为非法动作，纠正为 CONTINUE_TRAVEL
- Notes: 行驶中车辆不得开始装卸

## Triggers

- 车辆 Status = MOVING
- 需要为车辆分配本 tick 动作
- 校验已生成的车辆动作是否合法

## Examples

### Example 1

Input:

  车辆 Status = MOVING，拟分配动作 = START_UNLOADING

Output:

  标记为非法动作，纠正为 CONTINUE_TRAVEL

Notes:

  行驶中车辆不得开始装卸
