---
id: "9290216c-c67f-52be-ab79-46f98e82fb76"
name: "信号相位通行校验"
description: "在离散时间步中判断车辆能否从某条边进入交叉口：仅当该边属于当前激活相位的 GreenEdges 时才允许进入。用于逐 tick 的车辆移动合法性判定。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号相位"
  - "通行校验"
  - "规则校验"
triggers:
  - "需要判定车辆能否进入交叉口"
  - "存在信号相位与 GreenEdges 定义"
  - "逐 tick 车辆移动合法性判定"
examples:
  - input: "车辆来源边属于当前激活相位的 GreenEdges"
    output: "允许进入交叉口（true）"
  - input: "车辆来源边不属于当前激活相位的 GreenEdges"
    output: "不允许进入交叉口（false）"
---

# 信号相位通行校验

在离散时间步中判断车辆能否从某条边进入交叉口：仅当该边属于当前激活相位的 GreenEdges 时才允许进入。用于逐 tick 的车辆移动合法性判定。

## Prompt

对每个待进入交叉口的车辆，读取其来源边与当前 tick 的激活相位，检查来源边是否在该相位的 GreenEdges 集合中；仅当属于时判定允许进入，否则判定不允许进入。输出布尔判定结果，不做装卸或容量等其他规则判断。

## Objective

依据当前相位绿灯边集合校验车辆进入交叉口的合法性
## Applicable Signals

- 车辆位于交叉口入口边并请求进入
- 当前 tick 存在激活相位及其 GreenEdges 定义

## Contraindications

- 无信号控制的路段
- 相位定义缺失或未激活

## Intervention Moves

- 确定车辆来源边
- 确定当前 tick 的激活相位
- 检查来源边是否属于该相位的 GreenEdges
- 输出允许或不允许进入的布尔判定

## Workflow Steps

- 识别待进入交叉口的车辆及其来源边
- 获取当前 tick 的激活相位
- 读取该相位的 GreenEdges 集合
- 判断来源边是否在 GreenEdges 中
- 输出该车辆本 tick 是否允许进入交叉口的布尔判定

## Constraints

- 仅当来源边属于当前激活相位的 GreenEdges 时才允许进入
- 判定基于当前 tick 的激活相位，不跨相位推断

## Cautions

- 相位定义缺失或未激活时不应执行本校验
- 本技能仅处理信号通行校验，不涉及装卸、容量或冲突规则

## Output Contract

- 输出该车辆本 tick 是否允许进入交叉口的布尔判定

## Example Therapist Responses

### Example 1

- Client/Input: 车辆来源边属于当前激活相位的 GreenEdges
- Therapist/Output: 允许进入交叉口（true）

### Example 2

- Client/Input: 车辆来源边不属于当前激活相位的 GreenEdges
- Therapist/Output: 不允许进入交叉口（false）

## Triggers

- 需要判定车辆能否进入交叉口
- 存在信号相位与 GreenEdges 定义
- 逐 tick 车辆移动合法性判定

## Examples

### Example 1

Input:

  车辆来源边属于当前激活相位的 GreenEdges

Output:

  允许进入交叉口（true）

### Example 2

Input:

  车辆来源边不属于当前激活相位的 GreenEdges

Output:

  不允许进入交叉口（false）
