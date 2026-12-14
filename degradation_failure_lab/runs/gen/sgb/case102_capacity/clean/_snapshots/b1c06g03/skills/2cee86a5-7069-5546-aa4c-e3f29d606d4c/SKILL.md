---
id: "2cee86a5-7069-5546-aa4c-e3f29d606d4c"
name: "封路事件车辆准入控制规则"
description: "在 CLOSE_EDGE 事件活跃期间判定车辆能否进入受影响边：已在边上的车辆继续正常行驶，禁止任何新车辆进入；事件结束后恢复基线准入。用于事件解析阶段的封路准入控制。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "封路"
  - "准入控制"
  - "事件解析"
  - "CLOSE_EDGE"
triggers:
  - "CLOSE_EDGE事件处于活跃状态"
  - "需要决定车辆能否进入某条边"
  - "事件解析阶段处理封路事件"
examples:
  - input: "CLOSE_EDGE事件活跃，车辆A已在受影响边上，车辆B试图进入该边"
    output: "车辆A：允许继续行驶；车辆B：拒绝进入"
    notes: "封路期间仅限制新进入"
---

# 封路事件车辆准入控制规则

在 CLOSE_EDGE 事件活跃期间判定车辆能否进入受影响边：已在边上的车辆继续正常行驶，禁止任何新车辆进入；事件结束后恢复基线准入。用于事件解析阶段的封路准入控制。

## Prompt

当 CLOSE_EDGE 事件处于活跃状态且需要判定车辆能否进入某条边时，按以下规则执行：
1. 确认事件类型为 CLOSE_EDGE 且当前 tick 满足 StartTick <= t < EndTick（事件活跃）。
2. 对已在受影响边上的车辆：允许其继续正常行驶，不做拦截。
3. 对试图新进入该边的车辆：拒绝进入，直至事件结束。
4. 当 t >= EndTick 后，边恢复基线属性（除非被其他活跃事件修改），准入限制解除。
5. 输出每辆相关车辆的进入决策（允许/拒绝）及依据。

## Objective

在封路事件活跃期间正确限制新车辆进入
## Applicable Signals

- CLOSE_EDGE事件处于活跃状态
- 需要决定车辆能否进入某条边

## Contraindications

- 事件类型为REDUCE_CAPACITY
- 事件未生效（t不在活跃区间内）

## Intervention Moves

- 判定事件类型为CLOSE_EDGE且当前tick在[StartTick, EndTick)区间内
- 对已在边上的车辆放行继续行驶
- 对新进入车辆拒绝准入
- 事件结束后恢复基线准入

## Workflow Steps

- 确认事件类型为CLOSE_EDGE
- 校验当前tick满足StartTick <= t < EndTick
- 对已在边上的车辆允许继续行驶
- 对试图新进入的车辆拒绝进入
- 事件结束后恢复边基线属性与准入

## Constraints

- EndTick为排他边界，t >= EndTick 时事件不再生效
- 已在边上的车辆不受封路影响
- 封路期间不得有新车辆进入

## Cautions

- 若同时存在其他活跃事件修改该边属性，需按事件解析阶段规则合并处理
- 事件结束后仅在无其他活跃事件修改时恢复基线属性

## Output Contract

- 封路期间车辆进入决策（允许/拒绝），并说明依据（事件类型、活跃区间、车辆是否已在边上）

## Example Therapist Responses

### Example 1

- Client/Input: CLOSE_EDGE事件活跃，车辆A已在受影响边上，车辆B试图进入该边
- Therapist/Output: 车辆A：允许继续行驶；车辆B：拒绝进入
- Notes: 封路期间仅限制新进入

## Triggers

- CLOSE_EDGE事件处于活跃状态
- 需要决定车辆能否进入某条边
- 事件解析阶段处理封路事件

## Examples

### Example 1

Input:

  CLOSE_EDGE事件活跃，车辆A已在受影响边上，车辆B试图进入该边

Output:

  车辆A：允许继续行驶；车辆B：拒绝进入

Notes:

  封路期间仅限制新进入
