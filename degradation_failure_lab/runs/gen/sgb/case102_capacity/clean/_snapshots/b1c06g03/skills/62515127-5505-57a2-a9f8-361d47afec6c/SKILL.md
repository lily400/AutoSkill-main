---
id: "62515127-5505-57a2-a9f8-361d47afec6c"
name: "MOVING 车辆动作合法性校验"
description: "当车辆状态为 MOVING 且位于某条边上时，校验其本 tick 唯一合法动作为 CONTINUE_TRAVEL，禁止开始装货或卸货。用于每 tick 生成或校验车辆动作。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "车辆动作"
  - "状态约束"
  - "合法性校验"
triggers:
  - "车辆 Status = MOVING 且位于某条边上"
  - "需要为车辆生成或校验本 tick 的合法动作"
---

# MOVING 车辆动作合法性校验

当车辆状态为 MOVING 且位于某条边上时，校验其本 tick 唯一合法动作为 CONTINUE_TRAVEL，禁止开始装货或卸货。用于每 tick 生成或校验车辆动作。

## Prompt

对每辆 Status = MOVING 且位于某条边上的车辆，判定其本 tick 合法动作集合仅含 CONTINUE_TRAVEL。若候选动作包含装货或卸货，则判定为非法并剔除，仅保留 CONTINUE_TRAVEL。输出该车辆本 tick 的合法动作集合。

## Objective

确保处于 MOVING 状态的车辆只执行 CONTINUE_TRAVEL，不触发装卸动作
## Applicable Signals

- 车辆 Status = MOVING
- 车辆位于某条边上

## Contraindications

- 车辆处于装卸或停驻状态
- 车辆尚未进入任何边

## Intervention Moves

- 读取车辆 Status 与所在边
- 将合法动作集合限定为 CONTINUE_TRAVEL
- 剔除装货/卸货等非法动作

## Workflow Steps

- 确认车辆 Status = MOVING 且位于某条边上
- 将本 tick 合法动作集合设为仅含 CONTINUE_TRAVEL
- 若候选动作含装货或卸货，标记为非法并剔除
- 输出该车辆本 tick 的合法动作集合

## Constraints

- MOVING 车辆不得开始装货或卸货
- MOVING 车辆唯一合法动作为 CONTINUE_TRAVEL

## Cautions

- 仅在车辆确实位于边上且状态为 MOVING 时适用
- 不涉及容量与队列规则判定

## Output Contract

- 输出该车辆本 tick 的合法动作集合，仅含 CONTINUE_TRAVEL

## Triggers

- 车辆 Status = MOVING 且位于某条边上
- 需要为车辆生成或校验本 tick 的合法动作
