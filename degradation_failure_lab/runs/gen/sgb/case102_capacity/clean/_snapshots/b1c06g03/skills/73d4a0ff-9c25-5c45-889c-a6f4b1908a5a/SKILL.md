---
id: "73d4a0ff-9c25-5c45-889c-a6f4b1908a5a"
name: "信号相位进入判定"
description: "在逐 tick 推进交通仿真时，根据当前 tick 对信号周期取模确定所处相位，判断目标边是否绿灯，从而给出车辆能否进入下游节点的布尔判定及依据相位。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号相位"
  - "通行判定"
  - "逐tick"
triggers:
  - "需要判断某车辆在某 tick 能否进入下游节点"
  - "存在多相位信号且各边绿灯时段不同"
  - "逐 tick 推进仿真并需判定通行资格"
examples:
  - input: "tick 6，周期 6，Phase A 为 t mod 6 = 0，目标边 E2 在 Phase A 绿灯"
    output: "可进入；依据相位 Phase A（6 mod 6 = 0）"
    notes: "E2 绿灯"
  - input: "tick 6，周期 6，Phase B 为 ticks 2-3 modulo 6，目标边 E5 仅在 Phase B 绿灯"
    output: "不可进入；E5 非绿灯，需等待 Phase B（tick 8 或 9）"
    notes: "E5 在 Phase A 非绿灯"
---

# 信号相位进入判定

在逐 tick 推进交通仿真时，根据当前 tick 对信号周期取模确定所处相位，判断目标边是否绿灯，从而给出车辆能否进入下游节点的布尔判定及依据相位。

## Prompt

输入当前 tick、信号周期长度与相位划分（各相位对应的 tick 模值区间）、目标边在各相位的绿灯状态。先计算 t mod 周期，确定所处相位；再查该相位下目标边是否绿灯；输出是否可进入目标节点的布尔判定，并注明依据相位与模运算结果。若目标边非绿灯，判定为不可进入，并说明需等待的相位。

## Objective

在给定 tick 与信号相位配置下判定车辆能否进入目标节点
## Applicable Signals

- 目标边受多相位信号控制
- 各边绿灯时段按相位不同
- 需要单次通行资格判定

## Contraindications

- 无信号控制的路段
- 需要计算容量或排队而非通行资格

## Intervention Moves

- 计算 t mod 周期长度
- 将模值映射到相位区间
- 查询该相位下目标边绿灯状态
- 输出布尔判定与依据相位

## Workflow Steps

- 读取当前 tick、信号周期长度与相位划分
- 计算 t mod 周期，确定所处相位
- 查询该相位下目标边是否绿灯
- 若绿灯则判定可进入，否则判定需等待并指出可用相位
- 输出布尔判定及依据相位

## Constraints

- 判定仅针对单次通行资格，不涉及容量或事件处理
- 相位划分须以信号配置为准，不得臆造

## Cautions

- 不同边在同一相位下绿灯状态可能不同，需逐边查询
- 非绿灯时须给出等待相位而非仅返回否

## Output Contract

- 输出该车辆在该 tick 是否可进入目标节点的布尔判定，并注明依据相位与模运算结果；不可进入时说明需等待的相位。

## Example Therapist Responses

### Example 1

- Client/Input: tick 6，周期 6，Phase A 为 t mod 6 = 0，目标边 E2 在 Phase A 绿灯
- Therapist/Output: 可进入；依据相位 Phase A（6 mod 6 = 0）
- Notes: E2 绿灯

### Example 2

- Client/Input: tick 6，周期 6，Phase B 为 ticks 2-3 modulo 6，目标边 E5 仅在 Phase B 绿灯
- Therapist/Output: 不可进入；E5 非绿灯，需等待 Phase B（tick 8 或 9）
- Notes: E5 在 Phase A 非绿灯

## Triggers

- 需要判断某车辆在某 tick 能否进入下游节点
- 存在多相位信号且各边绿灯时段不同
- 逐 tick 推进仿真并需判定通行资格

## Examples

### Example 1

Input:

  tick 6，周期 6，Phase A 为 t mod 6 = 0，目标边 E2 在 Phase A 绿灯

Output:

  可进入；依据相位 Phase A（6 mod 6 = 0）

Notes:

  E2 绿灯

### Example 2

Input:

  tick 6，周期 6，Phase B 为 ticks 2-3 modulo 6，目标边 E5 仅在 Phase B 绿灯

Output:

  不可进入；E5 非绿灯，需等待 Phase B（tick 8 或 9）

Notes:

  E5 在 Phase A 非绿灯
