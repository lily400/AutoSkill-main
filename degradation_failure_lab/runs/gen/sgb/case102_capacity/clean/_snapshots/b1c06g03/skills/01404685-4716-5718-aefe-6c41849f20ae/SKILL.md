---
id: "01404685-4716-5718-aefe-6c41849f20ae"
name: "离线车辆激活判定"
description: "在每 tick 更新或调度前筛选车辆状态，识别 OFFLINE 车辆并将其排除在可执行动作集合之外，直到场景或控制器显式重新激活该车辆。"
version: "0.1.0"
tags:
  - "物流仿真"
  - "车辆状态"
  - "状态筛选"
  - "tick更新"
triggers:
  - "执行 tick 更新循环时遍历车辆"
  - "控制器考虑调度某车辆"
examples:
  - input: "tick 更新前遍历车辆，某车辆状态为 OFFLINE"
    output: "该车辆被排除出可执行动作集合，本 tick 不移动、不装卸货物"
    notes: "仅在显式重新激活后才恢复"
---

# 离线车辆激活判定

在每 tick 更新或调度前筛选车辆状态，识别 OFFLINE 车辆并将其排除在可执行动作集合之外，直到场景或控制器显式重新激活该车辆。

## Prompt

遍历当前车辆集合，检查每辆车的状态。若车辆状态为 OFFLINE，则将其排除出本 tick 的可执行动作集合，不对其执行移动或装卸货物动作；仅当场景或控制器显式重新激活该车辆后，才将其纳入可执行动作集合。输出可执行动作的车辆集合。

## Objective

正确排除离线车辆，避免对其执行移动或装卸动作
## Applicable Signals

- 执行 tick 更新循环时遍历车辆
- 控制器考虑调度某车辆

## Contraindications

- 车辆已被显式重新激活时不应再将其视为离线排除

## Intervention Moves

- 检查车辆状态字段
- 将 OFFLINE 车辆排除出可执行动作集合
- 仅在显式重新激活后纳入该车辆

## Workflow Steps

- 遍历当前车辆集合
- 读取每辆车的状态
- 若状态为 OFFLINE，则标记为不可执行动作
- 对非 OFFLINE 车辆保留在可执行动作集合中
- 输出可执行动作的车辆集合

## Constraints

- OFFLINE 车辆不得移动
- OFFLINE 车辆不得处理货物
- 只有场景或控制器显式重新激活后，车辆才可恢复动作

## Cautions

- 不要将 OFFLINE 车辆误纳入调度候选
- 重新激活必须来自显式决策，不能自行推断

## Output Contract

- 返回可执行动作的车辆集合，其中已排除所有 OFFLINE 车辆。

## Example Therapist Responses

### Example 1

- Client/Input: tick 更新前遍历车辆，某车辆状态为 OFFLINE
- Therapist/Output: 该车辆被排除出可执行动作集合，本 tick 不移动、不装卸货物
- Notes: 仅在显式重新激活后才恢复

## Triggers

- 执行 tick 更新循环时遍历车辆
- 控制器考虑调度某车辆

## Examples

### Example 1

Input:

  tick 更新前遍历车辆，某车辆状态为 OFFLINE

Output:

  该车辆被排除出可执行动作集合，本 tick 不移动、不装卸货物

Notes:

  仅在显式重新激活后才恢复
