---
id: "529ff441-b171-5232-adcd-aec2209b7721"
name: "多节点信号周期配置解析"
description: "将输入中多个信号节点的周期长度、相位 tick 区间与绿灯边整理为按节点组织的可查询结构化配置表，用于仿真初始化阶段建立信号规则。"
version: "0.1.0"
tags:
  - "交通仿真"
  - "信号配置"
  - "规则结构化"
  - "仿真初始化"
triggers:
  - "仿真开始前需加载信号节点规则"
  - "需要跨节点统一查询相位配置"
examples:
  - input: "Node N4 is signalized ... CycleLength = 4 ticks. Phase 1 (ticks 0-1 mod 4): GreenEdges = {E3}. Phase 2 (ticks 2-3 mod 4): GreenEdges = {E20}."
    output: "节点 N4：CycleLength=4；Phase 1：ticks 0-1 mod 4，GreenEdges={E3}；Phase 2：ticks 2-3 mod 4，GreenEdges={E20}。"
---

# 多节点信号周期配置解析

将输入中多个信号节点的周期长度、相位 tick 区间与绿灯边整理为按节点组织的可查询结构化配置表，用于仿真初始化阶段建立信号规则。

## Prompt

读取给定信号节点定义，逐节点提取 CycleLength、相位名称、相位 tick 区间（含 mod 周期）与 GreenEdges 集合，按节点组织为可查询配置表；保持原文边与相位对应关系，不推断未给出的节点或相位。

## Objective

将信号节点周期与相位定义整理为可查询配置
## Applicable Signals

- 仿真开始前需加载信号节点规则
- 需要跨节点统一查询相位配置

## Contraindications

- 仅需单次相位判定
- 节点无信号配置

## Intervention Moves

- 逐节点提取 CycleLength
- 逐相位记录 tick 区间与 mod 周期
- 记录每个相位的 GreenEdges 集合
- 按节点组织为配置表

## Workflow Steps

- 识别输入中所有被信号化的节点
- 对每个节点提取 CycleLength
- 对每个相位提取 tick 区间与 mod 周期
- 记录各相位 GreenEdges 集合
- 按节点汇总为可查询配置表

## Constraints

- 仅整理输入中明确给出的节点与相位
- 保持边与相位的原始对应关系
- 不推断未给出的相位或绿灯边

## Cautions

- 相位 tick 区间以 mod 周期表示，需保留周期语义
- 不同节点周期长度可能不同，不可跨节点套用

## Output Contract

- 按节点组织的周期与相位绿灯边配置表

## Example Therapist Responses

### Example 1

- Client/Input: Node N4 is signalized ... CycleLength = 4 ticks. Phase 1 (ticks 0-1 mod 4): GreenEdges = {E3}. Phase 2 (ticks 2-3 mod 4): GreenEdges = {E20}.
- Therapist/Output: 节点 N4：CycleLength=4；Phase 1：ticks 0-1 mod 4，GreenEdges={E3}；Phase 2：ticks 2-3 mod 4，GreenEdges={E20}。

## Triggers

- 仿真开始前需加载信号节点规则
- 需要跨节点统一查询相位配置

## Examples

### Example 1

Input:

  Node N4 is signalized ... CycleLength = 4 ticks. Phase 1 (ticks 0-1 mod 4): GreenEdges = {E3}. Phase 2 (ticks 2-3 mod 4): GreenEdges = {E20}.

Output:

  节点 N4：CycleLength=4；Phase 1：ticks 0-1 mod 4，GreenEdges={E3}；Phase 2：ticks 2-3 mod 4，GreenEdges={E20}。
