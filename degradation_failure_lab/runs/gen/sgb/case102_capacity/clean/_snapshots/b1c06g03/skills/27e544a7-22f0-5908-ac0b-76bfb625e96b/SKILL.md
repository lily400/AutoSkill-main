---
id: "27e544a7-22f0-5908-ac0b-76bfb625e96b"
name: "每 tick 合法动作选择与校验"
description: "为每个非离线车辆在单个 tick 内选择唯一合法动作（WAIT、ENTER_EDGE、CONTINUE_TRAVEL、START_LOADING、START_UNLOADING、GO_OFFLINE、GO_ONLINE），并将动作作为待校验请求交由容量与冲突检查阶段处理。"
version: "0.1.0"
tags:
  - "AFN"
  - "交通仿真"
  - "动作选择"
  - "逐tick"
  - "合法性校验"
triggers:
  - "需要为车辆生成下一 tick 动作"
  - "校验某车辆动作是否合法"
  - "需要将动作请求提交至容量与冲突检查阶段"
examples:
  - input: "车辆在节点，Status = IDLE_AT_NODE，需进入某出边"
    output: "ENTER_EDGE(edgeID)，标记为待校验请求"
    notes: "需确认该边为当前节点的出边"
  - input: "车辆 Status = MOVING，位于边上"
    output: "CONTINUE_TRAVEL"
    notes: "MOVING 状态唯一合法动作"
---

# 每 tick 合法动作选择与校验

为每个非离线车辆在单个 tick 内选择唯一合法动作（WAIT、ENTER_EDGE、CONTINUE_TRAVEL、START_LOADING、START_UNLOADING、GO_OFFLINE、GO_ONLINE），并将动作作为待校验请求交由容量与冲突检查阶段处理。

## Prompt

对每个非离线车辆，在当前 tick 只选择一个合法动作，并输出为待校验请求。

执行要点：
1. 确认车辆状态：若 Status = MOVING（在边上），唯一合法动作是 CONTINUE_TRAVEL，不得请求装卸。
2. 从合法动作列表中选择恰好一个：WAIT、ENTER_EDGE(edgeID)、CONTINUE_TRAVEL、START_LOADING(consignmentIDs)、START_UNLOADING(consignmentIDs)、GO_OFFLINE、GO_ONLINE。
3. 校验动作前置条件：ENTER_EDGE 需车辆当前在节点且边为出边；START_LOADING 需在当前节点；START_UNLOADING 需目标或允许中转节点与当前节点匹配且货物在车上；GO_OFFLINE 需在 HomeDepot；GO_ONLINE 需在 HomeDepot 且当前为 OFFLINE。
4. 将动作标记为“请求”，不在此阶段判定容量或冲突结果。
5. 输出每辆车每 tick 一条动作请求记录。

## Objective

为每辆车每 tick 生成唯一合法动作请求并交由容量冲突阶段校验
## Applicable Signals

- 车辆状态为非离线
- 进入新的仿真 tick
- 需要生成或复核车辆动作

## Contraindications

- 车辆处于 MOVING 状态却请求装卸
- 需要跨阶段整体仿真流程编排
- 需要在此阶段直接判定容量或冲突结果

## Intervention Moves

- 判定车辆当前状态（在节点或在边）
- 从合法动作列表中选取唯一动作
- 校验动作前置条件
- 将动作标记为待校验请求

## Workflow Steps

- 读取车辆当前状态与位置
- 若 Status = MOVING，仅允许 CONTINUE_TRAVEL
- 否则从合法动作列表中选择恰好一个动作
- 校验所选动作的前置条件是否满足
- 将动作记录为待校验请求并输出

## Constraints

- 每个非离线车辆每 tick 只能选择一个动作
- 动作在容量与冲突检查阶段之前仅为请求，不视为已生效
- MOVING 状态车辆不得开始装卸

## Cautions

- 不要在本阶段判定容量或冲突结果
- GO_ONLINE 仅在车辆已处于 HomeDepot 且为 OFFLINE 时合法
- GO_OFFLINE 仅在车辆处于 HomeDepot 时合法

## Output Contract

- 每辆车每 tick 一条合法动作请求记录，标记为待校验，交由容量与冲突检查阶段处理。

## Example Therapist Responses

### Example 1

- Client/Input: 车辆在节点，Status = IDLE_AT_NODE，需进入某出边
- Therapist/Output: ENTER_EDGE(edgeID)，标记为待校验请求
- Notes: 需确认该边为当前节点的出边

### Example 2

- Client/Input: 车辆 Status = MOVING，位于边上
- Therapist/Output: CONTINUE_TRAVEL
- Notes: MOVING 状态唯一合法动作

## Triggers

- 需要为车辆生成下一 tick 动作
- 校验某车辆动作是否合法
- 需要将动作请求提交至容量与冲突检查阶段

## Examples

### Example 1

Input:

  车辆在节点，Status = IDLE_AT_NODE，需进入某出边

Output:

  ENTER_EDGE(edgeID)，标记为待校验请求

Notes:

  需确认该边为当前节点的出边

### Example 2

Input:

  车辆 Status = MOVING，位于边上

Output:

  CONTINUE_TRAVEL

Notes:

  MOVING 状态唯一合法动作
