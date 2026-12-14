---
id: "af6994c0-a081-5fbe-b3e4-4714ff8ba5a1"
name: "装卸作业互斥锁定规则"
description: "当车辆处于 LOADING 或 UNLOADING 状态（存在进行中的装卸作业）时，拒绝其本 tick 的移动动作和启动新作业动作，保持装卸状态与移动状态互斥。"
version: "0.1.0"
tags:
  - "action_legality"
  - "state_mutex"
  - "loading"
  - "unloading"
  - "guard"
triggers:
  - "车辆状态为 LOADING 或 UNLOADING"
  - "校验车辆本 tick 可执行动作"
  - "需要判断车辆能否移动或启动新作业"
examples:
  - input: "车辆状态为 LOADING，本 tick 请求移动。"
    output: "拒绝移动动作，车辆保持 LOADING 状态。"
  - input: "车辆状态为 UNLOADING，本 tick 请求启动新作业。"
    output: "拒绝启动新作业，车辆保持 UNLOADING 状态。"
---

# 装卸作业互斥锁定规则

当车辆处于 LOADING 或 UNLOADING 状态（存在进行中的装卸作业）时，拒绝其本 tick 的移动动作和启动新作业动作，保持装卸状态与移动状态互斥。

## Prompt

在动作合法性校验阶段，读取车辆当前状态。若车辆状态为 LOADING 或 UNLOADING（即存在进行中的装卸作业），则拒绝该车辆本 tick 的移动动作和任何新作业启动动作，保持状态一致；仅允许装卸作业按 HandlingRate 继续推进。若车辆无进行中作业或状态不是 LOADING/UNLOADING，则不适用本规则。本规则仅约束动作合法性，不负责推进 WorkUnits 进度或判定作业完成。

## Objective

防止装卸中车辆执行移动或新作业导致状态冲突
## Applicable Signals

- 车辆状态为 LOADING
- 车辆状态为 UNLOADING
- 存在进行中的装卸作业

## Contraindications

- 车辆无进行中作业
- 车辆状态不是 LOADING 或 UNLOADING

## Intervention Moves

- 读取车辆当前状态
- 若状态为 LOADING/UNLOADING 则拒绝移动动作
- 若状态为 LOADING/UNLOADING 则拒绝启动新作业
- 保持装卸作业继续推进

## Workflow Steps

- 读取车辆当前状态。
- 若状态为 LOADING 或 UNLOADING，判定存在进行中作业。
- 拒绝该车辆本 tick 的移动动作。
- 拒绝该车辆本 tick 启动新作业的动作。
- 允许装卸作业按 HandlingRate 继续推进，保持状态一致。

## Constraints

- 作业进行期间车辆不能移动。
- 作业进行期间车辆不能启动另一个作业。
- 仅当车辆状态为 LOADING 或 UNLOADING 时触发本规则。

## Cautions

- 本规则仅约束动作合法性，不负责推进 WorkUnits 进度。
- 作业完成判定由装卸进度逻辑处理，不在本规则范围内。

## Output Contract

- 装卸中车辆被拒绝移动或新作业，状态保持一致。

## Example Therapist Responses

### Example 1

- Client/Input: 车辆状态为 LOADING，本 tick 请求移动。
- Therapist/Output: 拒绝移动动作，车辆保持 LOADING 状态。

### Example 2

- Client/Input: 车辆状态为 UNLOADING，本 tick 请求启动新作业。
- Therapist/Output: 拒绝启动新作业，车辆保持 UNLOADING 状态。

## Triggers

- 车辆状态为 LOADING 或 UNLOADING
- 校验车辆本 tick 可执行动作
- 需要判断车辆能否移动或启动新作业

## Examples

### Example 1

Input:

  车辆状态为 LOADING，本 tick 请求移动。

Output:

  拒绝移动动作，车辆保持 LOADING 状态。

### Example 2

Input:

  车辆状态为 UNLOADING，本 tick 请求启动新作业。

Output:

  拒绝启动新作业，车辆保持 UNLOADING 状态。
