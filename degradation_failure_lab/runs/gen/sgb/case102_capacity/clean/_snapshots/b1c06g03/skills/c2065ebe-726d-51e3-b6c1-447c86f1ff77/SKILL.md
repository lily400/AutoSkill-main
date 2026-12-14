---
id: "c2065ebe-726d-51e3-b6c1-447c86f1ff77"
name: "信号交叉口绿灯放行规则"
description: "在信号化下游节点，依据信号组绿灯相位与入边队列到达顺序（FIFO）判定本 tick 可进入交叉口的车辆序列。用于每 tick 车辆移动决策中需要确定绿灯放行对象时。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号控制"
  - "交叉口放行"
  - "FIFO"
  - "每tick决策"
  - "车辆放行"
  - "AFN"
triggers:
  - "下游节点为信号化节点"
  - "需要判定入边车辆能否在本tick进入交叉口"
  - "车辆已请求 ENTER_EDGE 且需按信号相位裁决"
  - "需要判定某条入边车辆能否在本tick进入交叉口"
  - "车辆已请求 ENTER_EDGE 且需按信号相位裁决释放"
examples:
  - input: "下游节点为信号化节点，入边 E1 信号组处于 GREEN，队列到达顺序为 V3、V1、V2。"
    output: "本 tick 放行序列：V3、V1、V2（按 FIFO）。"
    notes: "仅 GREEN 信号组入边放行。"
  - input: "下游节点为信号化节点，入边 E2 信号组处于 RED。"
    output: "本 tick 该入边不放行任何车辆。"
    notes: "非 GREEN 相位入边车辆执行 WAIT。"
  - input: "下游节点为信号化节点，某入边信号组处于 GREEN 相位，队列中有多辆车按到达顺序排队"
    output: "按到达顺序 FIFO 依次放行该入边车辆，其余非绿灯入边车辆保持等待"
    notes: "绿灯相位与FIFO顺序共同决定放行序列"
---

# 信号交叉口绿灯放行规则

在信号化下游节点，依据信号组绿灯相位与入边队列到达顺序（FIFO）判定本 tick 可进入交叉口的车辆序列。用于每 tick 车辆移动决策中需要确定绿灯放行对象时。

## Prompt

当车辆请求进入信号化下游节点时，先确认该入边所属信号组是否处于 GREEN 相位；仅对处于 GREEN 的入边，按车辆到达节点队列的先后顺序（FIFO）依次放行。对未处于 GREEN 的入边，本 tick 不放行。若车辆不满足进入条件，则按规则在当前节点执行 WAIT。

## Objective

按信号相位与FIFO顺序确定绿灯期间可放行的车辆
## Applicable Signals

- 下游节点为信号化节点
- 入边已分配信号组
- 车辆已请求进入该边
- 车辆已请求 ENTER_EDGE

## Contraindications

- 下游节点无信号控制（应改用无信号优先级规则）
- 车辆尚未请求进入边
- 车辆尚未请求 ENTER_EDGE

## Intervention Moves

- 识别下游节点是否为信号化节点
- 查该入边所属信号组
- 判断信号组是否处于 GREEN 相位
- 对 GREEN 入边按到达队列顺序 FIFO 放行
- 对非 GREEN 入边本 tick 不放行
- 识别入边信号组
- 核对信号组是否处于 GREEN 相位
- 对绿灯入边按节点队列到达顺序 FIFO 放行
- 未满足条件车辆保持等待

## Workflow Steps

- 确认下游节点为信号化节点。
- 确定车辆所在入边对应的信号组。
- 检查该信号组在本 tick 是否处于 GREEN 相位。
- 若为 GREEN，按车辆到达节点队列的先后顺序（FIFO）依次放行。
- 若不为 GREEN，本 tick 不放行该入边车辆。
- 对未能满足进入条件的车辆，按规则在当前节点执行 WAIT。
- 确认下游节点为信号化节点且车辆已请求 ENTER_EDGE
- 确定车辆所在入边对应的信号组
- 判断该信号组在本tick是否处于 GREEN 相位
- 若为绿灯，按该入边节点队列的到达顺序（FIFO）依次放行
- 若为非绿灯或未满足条件，车辆保持等待
- 汇总本tick可放行车辆序列

## Constraints

- 仅处于 GREEN 相位的信号组入边可放行新车辆进入交叉口。
- 同一入边绿灯期间的放行顺序必须遵循到达队列的 FIFO 顺序。
- 本规则仅适用于信号化下游节点。
- 仅信号组处于 GREEN 相位的入边可释放新车辆进入交叉口
- 同一入边绿灯相位下必须按到达顺序 FIFO 放行
- 仅处理已请求 ENTER_EDGE 的车辆

## Cautions

- 无信号节点的放行由优先级排序规则控制，不可套用本规则。
- 若车辆到达与离开发生在同一 tick，需遵循到达先于离开的处理顺序。
- 无信号节点的优先级规则不适用于本技能
- 若车辆未满足放行条件，应保持等待而非强制放行

## Output Contract

- 输出本 tick 各绿灯信号组入边按 FIFO 放行的车辆序列。
- 输出本tick可放行的车辆序列（按入边与FIFO顺序），并明确其余车辆保持等待。

## Example Therapist Responses

### Example 1

- Client/Input: 下游节点为信号化节点，入边 E1 信号组处于 GREEN，队列到达顺序为 V3、V1、V2。
- Therapist/Output: 本 tick 放行序列：V3、V1、V2（按 FIFO）。
- Notes: 仅 GREEN 信号组入边放行。

### Example 2

- Client/Input: 下游节点为信号化节点，入边 E2 信号组处于 RED。
- Therapist/Output: 本 tick 该入边不放行任何车辆。
- Notes: 非 GREEN 相位入边车辆执行 WAIT。

### Example 3

- Client/Input: 下游节点为信号化节点，某入边信号组处于 GREEN 相位，队列中有多辆车按到达顺序排队
- Therapist/Output: 按到达顺序 FIFO 依次放行该入边车辆，其余非绿灯入边车辆保持等待
- Notes: 绿灯相位与FIFO顺序共同决定放行序列

## Triggers

- 下游节点为信号化节点
- 需要判定入边车辆能否在本tick进入交叉口
- 车辆已请求 ENTER_EDGE 且需按信号相位裁决
- 需要判定某条入边车辆能否在本tick进入交叉口
- 车辆已请求 ENTER_EDGE 且需按信号相位裁决释放

## Examples

### Example 1

Input:

  下游节点为信号化节点，入边 E1 信号组处于 GREEN，队列到达顺序为 V3、V1、V2。

Output:

  本 tick 放行序列：V3、V1、V2（按 FIFO）。

Notes:

  仅 GREEN 信号组入边放行。

### Example 2

Input:

  下游节点为信号化节点，入边 E2 信号组处于 RED。

Output:

  本 tick 该入边不放行任何车辆。

Notes:

  非 GREEN 相位入边车辆执行 WAIT。

### Example 3

Input:

  下游节点为信号化节点，某入边信号组处于 GREEN 相位，队列中有多辆车按到达顺序排队

Output:

  按到达顺序 FIFO 依次放行该入边车辆，其余非绿灯入边车辆保持等待

Notes:

  绿灯相位与FIFO顺序共同决定放行序列
