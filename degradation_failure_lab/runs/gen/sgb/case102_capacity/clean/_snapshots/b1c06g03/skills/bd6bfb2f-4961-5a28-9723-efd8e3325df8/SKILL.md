---
id: "bd6bfb2f-4961-5a28-9723-efd8e3325df8"
name: "信号相位通行判定"
description: "根据当前 tick 与信号周期相位，判定某条受信号控制的边是否处于绿灯可通行状态，从而决定车辆能否进入下游节点。用于逐 tick 推进仿真时判断车辆进入许可。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号相位"
  - "通行判定"
  - "逐tick推进"
triggers:
  - "需要判断车辆能否在某一 tick 进入下游节点"
  - "存在多相位信号且各边绿灯时段不同"
examples:
  - input: "周期 6，Phase A 为 t mod 6 = 0，Phase B 为 t mod 6 = 2-3；tick 6，E2 属 Phase A，E5 属 Phase B"
    output: "E2 在 tick 6 为绿灯可通行（Phase A）；E5 需等待，下次绿灯为 tick 8 或 9（Phase B）"
    notes: "同一 tick 不同边结论可能不同"
---

# 信号相位通行判定

根据当前 tick 与信号周期相位，判定某条受信号控制的边是否处于绿灯可通行状态，从而决定车辆能否进入下游节点。用于逐 tick 推进仿真时判断车辆进入许可。

## Prompt

给定当前 tick、信号周期长度与相位划分，以及目标边所属相位，先计算 t mod 周期，确定当前所处相位，再判断目标边在该相位是否为绿灯。若为绿灯则输出可通行结论及相位；否则输出需等待结论，并给出该边下一次绿灯的 tick 范围。仅做通行许可判定，不计算容量、排队或事件影响。

## Objective

依据信号相位规则判定指定边在当前 tick 是否允许车辆进入
## Applicable Signals

- 目标边受信号控制且属于某一相位
- 需要逐 tick 决定车辆进入许可
- 多相位信号下各边绿灯时段不同

## Contraindications

- 边无信号控制
- 需要计算容量或排队而非通行许可

## Intervention Moves

- 计算 t mod 周期长度
- 将余数映射到对应相位
- 查询目标边在该相位是否为绿灯
- 若为绿灯给出可通行结论，否则给出等待结论及下次绿灯 tick 范围

## Workflow Steps

- 确认目标边受信号控制并确定其所属相位
- 计算当前 tick 对信号周期取模
- 由余数确定当前相位
- 判断目标边在当前相位是否为绿灯
- 输出可通行或需等待结论，需等待时给出下次绿灯 tick 范围

## Constraints

- 判定仅基于信号相位，不叠加容量、排队或事件因素
- 相位划分与周期长度须来自给定信号设置

## Cautions

- 不同边可能属于不同相位，需逐边判定
- 取模结果需正确映射到相位区间，避免边界 tick 误判

## Output Contract

- 输出该边在当前 tick 的可通行/需等待结论及对应相位；需等待时附下次绿灯 tick 范围。

## Example Therapist Responses

### Example 1

- Client/Input: 周期 6，Phase A 为 t mod 6 = 0，Phase B 为 t mod 6 = 2-3；tick 6，E2 属 Phase A，E5 属 Phase B
- Therapist/Output: E2 在 tick 6 为绿灯可通行（Phase A）；E5 需等待，下次绿灯为 tick 8 或 9（Phase B）
- Notes: 同一 tick 不同边结论可能不同

## Triggers

- 需要判断车辆能否在某一 tick 进入下游节点
- 存在多相位信号且各边绿灯时段不同

## Examples

### Example 1

Input:

  周期 6，Phase A 为 t mod 6 = 0，Phase B 为 t mod 6 = 2-3；tick 6，E2 属 Phase A，E5 属 Phase B

Output:

  E2 在 tick 6 为绿灯可通行（Phase A）；E5 需等待，下次绿灯为 tick 8 或 9（Phase B）

Notes:

  同一 tick 不同边结论可能不同
