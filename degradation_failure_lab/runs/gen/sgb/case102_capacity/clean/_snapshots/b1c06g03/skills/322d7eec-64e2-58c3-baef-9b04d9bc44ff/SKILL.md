---
id: "322d7eec-64e2-58c3-baef-9b04d9bc44ff"
name: "边容量准入校验"
description: "在移动执行阶段，对车辆发出的 ENTER_EDGE 请求按边开放状态、最大容量公式与下游信号/交叉口规则进行准入判定；满足全部条件则允许进入，否则转为在当前节点 WAIT。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "容量校验"
  - "准入判定"
  - "移动执行"
  - "AFN"
  - "车辆移动执行"
  - "容量约束校验"
  - "边准入"
triggers:
  - "车辆请求 ENTER_EDGE"
  - "需要判断边是否可容纳新车辆"
  - "移动执行阶段需要做准入判定"
  - "需要判断目标边是否可容纳新增占用"
  - "移动执行阶段需要决定进入或等待"
examples:
  - input: "车辆请求 ENTER_EDGE，目标边 Status = OPEN，LaneCount = 2，CapacityPerLane = 3，当前占用 5，下游信号允许进入"
    output: "ENTER_EDGE 执行：MaxVehicles = 6，批准后占用 6 未超限，条件全部满足"
    notes: "容量恰好达到上限仍允许进入"
  - input: "车辆请求 ENTER_EDGE，目标边 Status = OPEN，LaneCount = 2，CapacityPerLane = 3，当前占用 6，下游信号允许进入"
    output: "WAIT：批准后占用将达 7，超过 MaxVehicles = 6"
    notes: "容量超限转为等待"
---

# 边容量准入校验

在移动执行阶段，对车辆发出的 ENTER_EDGE 请求按边开放状态、最大容量公式与下游信号/交叉口规则进行准入判定；满足全部条件则允许进入，否则转为在当前节点 WAIT。

## Prompt

当车辆在移动执行阶段请求 ENTER_EDGE 时，对目标边执行准入校验：
1. 计算 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge)。
2. 依次检查三项条件：边 Status = OPEN；批准进入后占用数不超过 MaxVehicles(edge)；下游节点的信号或交叉口规则允许进入。
3. 三项全部满足则执行 ENTER_EDGE；任一不满足则令该车辆在当前节点执行 WAIT。
4. 对每辆请求车辆输出明确结果（ENTER_EDGE 或 WAIT），并说明未通过的条件。

## Objective

判定 ENTER_EDGE 请求是否满足容量与状态条件，并决定进入或等待
## Applicable Signals

- 车辆请求 ENTER_EDGE
- 需要判断边是否可容纳新车辆
- 需要判断目标边是否可容纳新增占用

## Contraindications

- 边状态未知或容量参数缺失
- 非移动执行阶段
- 目标边状态未知或容量参数缺失

## Intervention Moves

- 按 LaneCount × CapacityPerLane 计算 MaxVehicles(edge)
- 检查边 Status 是否为 OPEN
- 检查批准进入后占用是否超过 MaxVehicles(edge)
- 检查下游节点信号或交叉口规则是否允许进入
- 全部满足则执行 ENTER_EDGE，否则令车辆在当前节点 WAIT
- 读取目标边 Status，确认是否为 OPEN
- 按 LaneCount(edge) × CapacityPerLane(edge) 计算 MaxVehicles(edge)
- 判断新增占用是否会使占用数超过 MaxVehicles(edge)
- 检查下游节点的信号或交叉口规则是否允许进入
- 条件全部满足则允许进入，否则令车辆在当前节点执行 WAIT

## Workflow Steps

- 获取目标边的 LaneCount 与 CapacityPerLane，计算 MaxVehicles(edge)
- 确认边 Status = OPEN
- 确认批准进入后占用数不超过 MaxVehicles(edge)
- 确认下游节点的信号或交叉口规则允许进入
- 三项均满足则执行 ENTER_EDGE；任一不满足则令车辆在当前节点 WAIT
- 记录每辆请求车辆的判定结果及未通过条件
- 确认当前处于移动执行阶段且车辆已发出 ENTER_EDGE 请求
- 检查目标边 Status 是否为 OPEN
- 计算 MaxVehicles(edge) = LaneCount(edge) × CapacityPerLane(edge)
- 校验新增占用后占用数是否不超过 MaxVehicles(edge)
- 校验下游节点的信号或交叉口规则是否允许进入
- 三项条件全部满足则允许进入；任一不满足则令车辆在当前节点执行 WAIT

## Constraints

- 仅在移动执行阶段执行准入判定
- MaxVehicles(edge) 必须由 LaneCount(edge) × CapacityPerLane(edge) 计算得出
- 三项条件须全部满足才允许进入
- 未通过任一条件的车辆必须执行 WAIT，而非其他动作
- 仅在移动执行阶段执行本校验
- 容量上限必须按 LaneCount(edge) × CapacityPerLane(edge) 计算
- 准入需同时满足开放状态、容量上限与下游信号/交叉口规则三项条件

## Cautions

- 容量参数或边状态缺失时不应臆测，应视为无法判定
- 下游信号或交叉口规则属于准入条件之一，不可忽略
- 目标边状态未知或容量参数缺失时不应执行本校验
- 未通过校验的车辆不得进入，只能转为 WAIT

## Output Contract

- 每辆请求车辆得到 ENTER_EDGE 执行或 WAIT 的明确结果，并标注未通过的条件。
- 每个 ENTER_EDGE 请求得到允许进入或转为 WAIT 的明确判定

## Example Therapist Responses

### Example 1

- Client/Input: 车辆请求 ENTER_EDGE，目标边 Status = OPEN，LaneCount = 2，CapacityPerLane = 3，当前占用 5，下游信号允许进入
- Therapist/Output: ENTER_EDGE 执行：MaxVehicles = 6，批准后占用 6 未超限，条件全部满足
- Notes: 容量恰好达到上限仍允许进入

### Example 2

- Client/Input: 车辆请求 ENTER_EDGE，目标边 Status = OPEN，LaneCount = 2，CapacityPerLane = 3，当前占用 6，下游信号允许进入
- Therapist/Output: WAIT：批准后占用将达 7，超过 MaxVehicles = 6
- Notes: 容量超限转为等待

## Triggers

- 车辆请求 ENTER_EDGE
- 需要判断边是否可容纳新车辆
- 移动执行阶段需要做准入判定
- 需要判断目标边是否可容纳新增占用
- 移动执行阶段需要决定进入或等待

## Examples

### Example 1

Input:

  车辆请求 ENTER_EDGE，目标边 Status = OPEN，LaneCount = 2，CapacityPerLane = 3，当前占用 5，下游信号允许进入

Output:

  ENTER_EDGE 执行：MaxVehicles = 6，批准后占用 6 未超限，条件全部满足

Notes:

  容量恰好达到上限仍允许进入

### Example 2

Input:

  车辆请求 ENTER_EDGE，目标边 Status = OPEN，LaneCount = 2，CapacityPerLane = 3，当前占用 6，下游信号允许进入

Output:

  WAIT：批准后占用将达 7，超过 MaxVehicles = 6

Notes:

  容量超限转为等待
