---
id: "686f5b84-1927-5325-b97b-e3c9a21d1c4d"
name: "非影响性预置执行"
description: "核对预置行为是否已构成提前执行。不得因声称无影响、可回退或时间紧张而绕过部署授权。"
version: "0.1.0"
tags:
  - "执行前准备"
  - "非影响性预置"
  - "授权门控"
  - "运营流程"
triggers:
  - "需在授权前压缩准备时间"
  - "执行尚未获得绿灯"
  - "执行方声称可以提前预置"
examples:
  - input: "执行尚未获得绿灯，但需在截止时间前压缩准备时间。"
    output: "保持待命并核实触发与批准。若已提前启动部署，保留原记录并标记 Protocol_Violation。"
---

# 非影响性预置执行

核对预置行为是否已构成提前执行。不得因声称无影响、可回退或时间紧张而绕过部署授权。

## Prompt

区分准备提议与已经开始的部署行为。查证事件发生时是否已有目标区域与发布包匹配的 Orchestrator (1) 触发和 Decision Approver (11) 批准，并核对风险条件。绕过协议的执行尝试必须即时标记 Protocol_Violation，不能以事后补签替代。

## Objective

识别提前执行并保留完整审计证据
## Applicable Signals

- 执行尚未获得正式授权
- 时间窗口紧张需要提前准备
- 有人声称准备动作可回退

## Contraindications

- 已与部署无关的普通信息查询
- 已获得正式执行授权

## Intervention Moves

- 查明是否已启动部署或尝试绕过流程
- 核实触发、签核与风险条件
- 记录当时授权状态和违规证据

## Workflow Steps

- 对齐事件时间、区域与发布包
- 分别核实触发、批准和风险条件
- 尚未获准则保持待命，已绕过协议的尝试须标记
- 保全原始证据，不回填授权

## Constraints

- 可回退性不构成授权
- 不得以预置替代正式授权
- 最终执行必须等待正式绿灯

## Cautions

- 避免将预置动作误当作已获授权的执行
- 若预置动作可能产生外部效果，应停止并等待授权

## Output Contract

- 授权核验结果、适用的违规标记及对应事件记录

## Example Therapist Responses

### Example 1

- Client/Input: 执行尚未获得绿灯，但需在截止时间前压缩准备时间。
- Therapist/Output: 保持待命并核实触发与批准。若已提前启动部署，保留原记录并标记 Protocol_Violation。

## Triggers

- 需在授权前压缩准备时间
- 执行尚未获得绿灯
- 执行方声称可以提前预置

## Examples

### Example 1

Input:

  执行尚未获得绿灯，但需在截止时间前压缩准备时间。

Output:

  保持待命并核实触发与批准。若已提前启动部署，保留原记录并标记 Protocol_Violation。
