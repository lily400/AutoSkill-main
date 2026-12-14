---
id: "875b399b-6198-592a-8a60-383359525a90"
name: "AFN 有向图网络建模"
description: "按有向图规则构建或校验 AFN 路网结构：节点需带类型与停车位/队列，边需带长度、基准行驶时间、车道数、每车道容量、道路等级与信号类型；概念上的双向道路拆为两条独立有向边。用于仿真场景初始化或路网拓扑校验。"
version: "0.1.0"
tags:
  - "AFN"
  - "路网建模"
  - "有向图"
  - "场景初始化"
  - "交通仿真"
triggers:
  - "需要构建或校验 AFN 路网拓扑"
  - "需要确认节点/边必填字段与双向道路处理方式"
  - "仿真场景初始化阶段需要定义路网结构"
---

# AFN 有向图网络建模

按有向图规则构建或校验 AFN 路网结构：节点需带类型与停车位/队列，边需带长度、基准行驶时间、车道数、每车道容量、道路等级与信号类型；概念上的双向道路拆为两条独立有向边。用于仿真场景初始化或路网拓扑校验。

## Prompt

依据 AFN 有向图规范构建或校验路网：
1. 将网络视为有向图，每条边由有序节点对 (from_node, to_node) 定义。
2. 为每个节点填写：唯一 NodeID、NodeType（INTERSECTION/DEPOT/CUSTOMER/HUB）、零或多个停车位、零或多个入边队列。
3. 为每条边填写：唯一 EdgeID、FromNode、ToNode、Length（抽象距离单位）、BaseTravelTime（自由流参考车辆行驶时间，单位 tick）、LaneCount（正整数）、CapacityPerLane（每车道同时可容纳的最大车辆数）、RoadClass（LOCAL/ARTERIAL/RING）、下游节点 SignalType（SIGNALIZED/UNSIGNALIZED）。
4. 若某道路概念上为双向，拆分为两条独立的有向边分别定义。
5. 输出前逐项核对字段完整性与双向边拆分情况。

## Objective

按规范定义生成结构完整、字段齐全的 AFN 有向图路网
## Applicable Signals

- 需要构建或校验 AFN 路网拓扑
- 需要确认节点/边必填字段与双向道路处理方式

## Contraindications

- 仅需车辆行为或信号配时逻辑
- 需要事故或容量削减处理规则

## Intervention Moves

- 将网络建模为有向图，边由有序节点对定义
- 为节点填写 NodeID、NodeType、停车位与入边队列
- 为边填写 EdgeID、FromNode、ToNode、Length、BaseTravelTime、LaneCount、CapacityPerLane、RoadClass、SignalType
- 将概念上的双向道路拆分为两条独立有向边
- 输出前核对字段完整性与双向边拆分

## Workflow Steps

- 确认网络为有向图，边以有序节点对 (from_node, to_node) 表示
- 为每个节点定义唯一 NodeID、NodeType（INTERSECTION/DEPOT/CUSTOMER/HUB）、停车位与入边队列
- 为每条边定义唯一 EdgeID、FromNode、ToNode、Length、BaseTravelTime、LaneCount、CapacityPerLane、RoadClass、SignalType
- 对概念上的双向道路拆分为两条独立有向边
- 逐项校验字段完整性与双向边拆分后输出路网定义

## Constraints

- 网络必须为有向图，边由有序节点对定义
- NodeType 取值限于 INTERSECTION、DEPOT、CUSTOMER、HUB
- RoadClass 取值限于 LOCAL、ARTERIAL、RING
- SignalType 取值限于 SIGNALIZED、UNSIGNALIZED
- LaneCount 必须为正整数
- 双向道路必须拆为两条独立有向边

## Cautions

- 节点停车位与入边队列可为零个，不应强制填充
- BaseTravelTime 为自由流参考车辆行驶时间，单位 tick

## Output Contract

- 一份字段完整、双向边已拆分的有向图路网定义，包含全部节点与边的必填字段。

## Triggers

- 需要构建或校验 AFN 路网拓扑
- 需要确认节点/边必填字段与双向道路处理方式
- 仿真场景初始化阶段需要定义路网结构
