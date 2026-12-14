---
id: "91cd3319-d960-5608-a9ac-76b52e30c824"
name: "AFN 迟到惩罚权重计算"
description: "根据货物优先级（LOW/STANDARD/HIGH/CRITICAL）查表确定每 tick 迟到惩罚权重，用于计算延误成本或评估服务水平与控制器目标。"
version: "0.1.0"
tags:
  - "AFN"
  - "迟到惩罚"
  - "优先级"
  - "成本计算"
  - "查表映射"
triggers:
  - "需要计算货物迟到惩罚"
  - "需要按优先级区分延误成本"
  - "评估服务水平或控制器目标时需单项惩罚权重"
examples:
  - input: "货物优先级为 HIGH 且已迟到"
    output: "每 tick 迟到惩罚权重 = 2.0"
  - input: "货物优先级为 CRITICAL 且已迟到"
    output: "每 tick 迟到惩罚权重 = 4.0"
---

# AFN 迟到惩罚权重计算

根据货物优先级（LOW/STANDARD/HIGH/CRITICAL）查表确定每 tick 迟到惩罚权重，用于计算延误成本或评估服务水平与控制器目标。

## Prompt

当需要为迟到货物计算延误成本时，先确认该货物确实处于迟到状态，再读取其优先级，按映射表赋予每 tick 迟到惩罚权重：LOW=0.5，STANDARD=1.0，HIGH=2.0，CRITICAL=4.0。仅输出该权重值，不计算网络服务总分。

## Objective

按优先级正确赋予迟到惩罚权重
## Applicable Signals

- 货物已迟到且需计算惩罚
- 已知货物优先级为 LOW/STANDARD/HIGH/CRITICAL 之一

## Contraindications

- 货物未迟到
- 需要计算网络服务总分而非单项惩罚

## Intervention Moves

- 确认货物处于迟到状态
- 读取货物优先级
- 按映射表赋予对应每 tick 惩罚权重

## Workflow Steps

- 确认该货物处于迟到状态
- 读取货物优先级
- 按映射表赋予权重：LOW=0.5，STANDARD=1.0，HIGH=2.0，CRITICAL=4.0
- 输出该每 tick 迟到惩罚权重值

## Constraints

- 权重仅由优先级决定，映射固定
- 本技能只输出单项惩罚权重，不计算网络服务总分

## Cautions

- 若货物未迟到则不应赋予惩罚权重
- 网络服务总分计算需另行处理，不在本技能范围内

## Output Contract

- 返回该货物对应的每 tick 迟到惩罚权重值（0.5/1.0/2.0/4.0）。

## Example Therapist Responses

### Example 1

- Client/Input: 货物优先级为 HIGH 且已迟到
- Therapist/Output: 每 tick 迟到惩罚权重 = 2.0

### Example 2

- Client/Input: 货物优先级为 CRITICAL 且已迟到
- Therapist/Output: 每 tick 迟到惩罚权重 = 4.0

## Triggers

- 需要计算货物迟到惩罚
- 需要按优先级区分延误成本
- 评估服务水平或控制器目标时需单项惩罚权重

## Examples

### Example 1

Input:

  货物优先级为 HIGH 且已迟到

Output:

  每 tick 迟到惩罚权重 = 2.0

### Example 2

Input:

  货物优先级为 CRITICAL 且已迟到

Output:

  每 tick 迟到惩罚权重 = 4.0
