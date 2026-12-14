---
id: "7a6e9eab-6dcc-5815-a865-97f808da1949"
name: "多相位信号周期取模相位判定"
description: "对具有明确 CycleLength 与相位 tick 区间的信号节点，用 tick 对 CycleLength 取模，定位所属相位并返回该相位的绿灯边集合。适用于不同周期长度节点的统一相位判定。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号控制"
  - "相位计算"
  - "取模映射"
triggers:
  - "节点有明确 CycleLength 与相位 tick 区间"
  - "需要跨不同周期节点统一计算相位"
  - "需要根据当前 tick 确定某信号节点的绿灯边"
examples:
  - input: "CycleLength=6，Phase A: ticks 0-1 mod 6 -> {E2,E10}；tick=1"
    output: "r=1，属于 Phase A，绿灯边 {E2,E10}"
  - input: "CycleLength=4，Phase 1: ticks 0-1 mod 4 -> {E3}；Phase 2: ticks 2-3 mod 4 -> {E20}；tick=5"
    output: "r=1，属于 Phase 1，绿灯边 {E3}"
---

# 多相位信号周期取模相位判定

对具有明确 CycleLength 与相位 tick 区间的信号节点，用 tick 对 CycleLength 取模，定位所属相位并返回该相位的绿灯边集合。适用于不同周期长度节点的统一相位判定。

## Prompt

输入：信号节点的 CycleLength 与各相位的 tick 区间（形如 ticks a-b mod C）及对应 GreenEdges，以及当前 tick。
步骤：1) 校验相位定义完整（CycleLength 存在、相位区间覆盖整个周期、每相位有 GreenEdges）。2) 计算 r = tick mod CycleLength。3) 找到满足 a <= r <= b 的相位。4) 返回该相位标识及其 GreenEdges。
输出：相位标识 + 绿灯边集合。若相位定义缺失或不完整，停止并报告无法判定，不要猜测。

## Objective

用取模运算将 tick 映射到相位区间并返回对应绿灯边
## Applicable Signals

- 节点声明了 CycleLength
- 相位以 ticks a-b mod C 形式给出
- 每个相位附带 GreenEdges 列表

## Contraindications

- 相位定义缺失或不完整
- 需要自适应信号控制（无固定周期相位表）

## Intervention Moves

- 校验相位区间覆盖完整周期
- 计算 tick mod CycleLength
- 按区间匹配相位
- 返回相位与绿灯边

## Workflow Steps

- 读取节点 CycleLength 与相位表
- 校验相位区间完整覆盖 0..CycleLength-1 且每相位有 GreenEdges
- 计算 r = tick mod CycleLength
- 匹配 a <= r <= b 的相位
- 输出相位标识与 GreenEdges

## Constraints

- 必须使用节点自身的 CycleLength 取模
- 相位区间必须完整覆盖整个周期
- 不得在相位定义不完整时推断绿灯边

## Cautions

- 不同节点周期长度不同，不可混用同一取模基数
- 区间边界为闭区间，注意端点归属

## Output Contract

- 返回 (tick mod CycleLength) 所属相位标识及对应绿灯边集合；若无法判定则返回明确的失败说明。

## Example Therapist Responses

### Example 1

- Client/Input: CycleLength=6，Phase A: ticks 0-1 mod 6 -> {E2,E10}；tick=1
- Therapist/Output: r=1，属于 Phase A，绿灯边 {E2,E10}

### Example 2

- Client/Input: CycleLength=4，Phase 1: ticks 0-1 mod 4 -> {E3}；Phase 2: ticks 2-3 mod 4 -> {E20}；tick=5
- Therapist/Output: r=1，属于 Phase 1，绿灯边 {E3}

## Triggers

- 节点有明确 CycleLength 与相位 tick 区间
- 需要跨不同周期节点统一计算相位
- 需要根据当前 tick 确定某信号节点的绿灯边

## Examples

### Example 1

Input:

  CycleLength=6，Phase A: ticks 0-1 mod 6 -> {E2,E10}；tick=1

Output:

  r=1，属于 Phase A，绿灯边 {E2,E10}

### Example 2

Input:

  CycleLength=4，Phase 1: ticks 0-1 mod 4 -> {E3}；Phase 2: ticks 2-3 mod 4 -> {E20}；tick=5

Output:

  r=1，属于 Phase 1，绿灯边 {E3}
