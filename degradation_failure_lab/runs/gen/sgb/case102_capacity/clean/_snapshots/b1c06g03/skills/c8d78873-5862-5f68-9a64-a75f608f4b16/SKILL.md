---
id: "c8d78873-5862-5f68-9a64-a75f608f4b16"
name: "控制器默认目标设定"
description: "当场景未明确指定控制器目标时，将控制器默认优化目标设定为最大化 Network Service Score；用于确定仿真控制器的优化方向。"
version: "0.1.0"
tags:
  - "AFN"
  - "控制器目标"
  - "Network Service Score"
  - "默认规则"
triggers:
  - "场景未明确指定控制器目标"
  - "需要配置控制器优化方向"
---

# 控制器默认目标设定

当场景未明确指定控制器目标时，将控制器默认优化目标设定为最大化 Network Service Score；用于确定仿真控制器的优化方向。

## Prompt

检查场景是否已明确声明控制器目标。若未声明，则将控制器目标设定为最大化 Network Service Score，并在控制器配置中明确记录该目标声明。若场景已声明其他目标，则遵循场景声明，不套用默认目标。

## Objective

确定控制器默认优化目标为最大化 Network Service Score
## Applicable Signals

- 场景描述中缺少控制器目标声明
- 需要为控制器配置优化方向

## Contraindications

- 场景已明确声明其他控制器目标时不应套用默认目标

## Intervention Moves

- 核对场景是否声明控制器目标
- 在无声明时套用默认目标：最大化 Network Service Score
- 在控制器配置中记录目标声明

## Workflow Steps

- 检查场景是否明确声明控制器目标
- 若未声明，设定目标为最大化 Network Service Score
- 若已声明，遵循场景声明
- 在控制器配置中记录最终目标声明

## Constraints

- 仅在场景未声明控制器目标时使用默认目标
- 不得覆盖场景已明确声明的目标

## Cautions

- 默认目标为规则约定，若场景另有说明须以场景为准

## Output Contract

- 控制器目标声明为最大化 Network Service Score（或在场景已声明时记录场景指定的目标）。

## Triggers

- 场景未明确指定控制器目标
- 需要配置控制器优化方向
