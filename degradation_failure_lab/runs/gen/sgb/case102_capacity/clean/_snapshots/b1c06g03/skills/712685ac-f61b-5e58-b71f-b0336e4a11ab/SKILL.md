---
id: "712685ac-f61b-5e58-b71f-b0336e4a11ab"
name: "AFN 离线车辆激活判定守卫"
description: "在仿真每 tick 推进前，判断状态为 OFFLINE 的车辆是否应保持静止；除非场景或控制器显式重新激活，否则离线车辆不得移动或处理货物。用于车辆状态更新循环中的前置守卫。"
version: "0.1.0"
tags:
  - "AFN"
  - "车辆状态"
  - "状态守卫"
  - "离线车辆"
  - "tick更新"
triggers:
  - "执行 tick 车辆更新循环"
  - "车辆状态为 OFFLINE"
  - "需要判断离线车辆是否可移动或处理货物"
examples:
  - input: "某车辆状态为 OFFLINE，本 tick 无场景或控制器激活决定。"
    output: "判定：跳过该车辆的移动与货物处理，记录为未激活。"
  - input: "某车辆状态为 OFFLINE，本 tick 控制器给出显式重新激活决定。"
    output: "判定：记录激活来源，允许该车辆后续更新。"
---

# AFN 离线车辆激活判定守卫

在仿真每 tick 推进前，判断状态为 OFFLINE 的车辆是否应保持静止；除非场景或控制器显式重新激活，否则离线车辆不得移动或处理货物。用于车辆状态更新循环中的前置守卫。

## Prompt

在每个 tick 的车辆更新阶段，先检查车辆状态。若状态为 OFFLINE，则跳过该车辆的移动与货物处理，除非本 tick 存在场景或控制器给出的显式重新激活决定；若存在显式激活，则记录激活来源并允许后续更新。输出判定记录，标明每辆离线车辆是被跳过还是被激活。

## Objective

确保离线车辆不被错误移动或处理货物
## Applicable Signals

- 车辆状态为 OFFLINE
- 进入 tick 更新循环
- 即将对车辆执行移动或货物处理

## Contraindications

- 车辆已被显式重新激活
- 车辆状态为 ACTIVE

## Intervention Moves

- 检查车辆状态字段
- 对 OFFLINE 车辆默认跳过移动与货物处理
- 检测是否存在场景或控制器的显式重新激活决定
- 记录跳过或激活的判定结果

## Workflow Steps

- 读取车辆当前状态。
- 若状态非 OFFLINE，按常规流程处理，不触发本守卫。
- 若状态为 OFFLINE，检查本 tick 是否有场景或控制器给出的显式重新激活决定。
- 无显式激活时，跳过该车辆的移动与货物处理。
- 有显式激活时，记录激活来源并允许后续更新。
- 输出判定记录。

## Constraints

- OFFLINE 车辆在无显式重新激活时不得移动。
- OFFLINE 车辆在无显式重新激活时不得处理货物。
- 重新激活必须来自场景或控制器的显式决定。

## Cautions

- 不要将状态为 ACTIVE 的车辆误判为离线而跳过。
- 不要因缺少激活记录而默认激活离线车辆。

## Output Contract

- 离线车辆被跳过或激活的判定记录，逐车标明状态、是否跳过、是否存在显式激活及其来源。

## Example Therapist Responses

### Example 1

- Client/Input: 某车辆状态为 OFFLINE，本 tick 无场景或控制器激活决定。
- Therapist/Output: 判定：跳过该车辆的移动与货物处理，记录为未激活。

### Example 2

- Client/Input: 某车辆状态为 OFFLINE，本 tick 控制器给出显式重新激活决定。
- Therapist/Output: 判定：记录激活来源，允许该车辆后续更新。

## Triggers

- 执行 tick 车辆更新循环
- 车辆状态为 OFFLINE
- 需要判断离线车辆是否可移动或处理货物

## Examples

### Example 1

Input:

  某车辆状态为 OFFLINE，本 tick 无场景或控制器激活决定。

Output:

  判定：跳过该车辆的移动与货物处理，记录为未激活。

### Example 2

Input:

  某车辆状态为 OFFLINE，本 tick 控制器给出显式重新激活决定。

Output:

  判定：记录激活来源，允许该车辆后续更新。
