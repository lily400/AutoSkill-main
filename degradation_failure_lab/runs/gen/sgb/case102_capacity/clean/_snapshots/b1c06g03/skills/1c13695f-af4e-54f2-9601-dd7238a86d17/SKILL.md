---
id: "1c13695f-af4e-54f2-9601-dd7238a86d17"
name: "AFN 控制器目标优先级规则"
description: "规定 AFN 仿真控制器的默认优化目标为最大化 Network Service Score，仅在场景显式声明时才启用次级目标（最小总行驶距离或最少车辆数）。用于在场景设置阶段确定控制器决策的优化方向。"
version: "0.1.0"
tags:
  - "AFN"
  - "控制器目标"
  - "Network Service Score"
  - "次级目标"
  - "场景设置"
triggers:
  - "需要确定控制器优化目标时"
  - "场景未显式声明目标时"
  - "场景设置阶段需要明确优化方向时"
examples:
  - input: "场景未声明任何优化目标"
    output: "主目标：最大化 Network Service Score；次级目标：无"
    notes: "默认情形"
  - input: "场景显式声明最小化总行驶距离"
    output: "主目标：最大化 Network Service Score；次级目标：最小化总行驶距离"
    notes: "次级目标仅在显式声明时启用"
---

# AFN 控制器目标优先级规则

规定 AFN 仿真控制器的默认优化目标为最大化 Network Service Score，仅在场景显式声明时才启用次级目标（最小总行驶距离或最少车辆数）。用于在场景设置阶段确定控制器决策的优化方向。

## Prompt

在确定 AFN 仿真控制器的优化方向时使用本规则：
1. 检查场景是否显式声明了主目标；若未声明，默认主目标为最大化 Network Service Score。
2. 检查场景是否显式声明次级目标（如最小总行驶距离、最少车辆数）；仅当显式声明时才将其纳入优化清单。
3. 输出确定的主目标与（如适用）次级目标清单，供后续控制器决策使用。
不要自行引入未声明的次级目标，也不要覆盖场景已显式指定的主目标。

## Objective

明确控制器优化目标的默认值与次级目标启用条件
## Applicable Signals

- 场景未显式声明主目标
- 需要确认是否启用次级目标
- 需要为控制器决策确定优化方向

## Contraindications

- 场景已显式指定其他主目标时
- 非 AFN 仿真场景

## Intervention Moves

- 检查场景是否显式声明主目标
- 未声明时默认采用最大化 Network Service Score
- 仅在显式声明时纳入次级目标（最小总行驶距离、最少车辆数）
- 输出主目标与次级目标清单

## Workflow Steps

- 检查场景是否显式声明主目标
- 若未声明，设定主目标为最大化 Network Service Score
- 检查场景是否显式声明次级目标
- 仅将显式声明的次级目标纳入清单
- 输出确定的主目标与次级目标清单

## Constraints

- 默认主目标为最大化 Network Service Score
- 次级目标仅在场景显式指定时适用
- 不得自行引入未声明的次级目标

## Cautions

- 次级目标不得替代或覆盖显式声明的主目标
- 未交付货物的延迟按 (FinalTick + 1 - DueTime) 计算，可能影响服务评分

## Output Contract

- 确定的主目标与（如适用）次级目标清单

## Example Therapist Responses

### Example 1

- Client/Input: 场景未声明任何优化目标
- Therapist/Output: 主目标：最大化 Network Service Score；次级目标：无
- Notes: 默认情形

### Example 2

- Client/Input: 场景显式声明最小化总行驶距离
- Therapist/Output: 主目标：最大化 Network Service Score；次级目标：最小化总行驶距离
- Notes: 次级目标仅在显式声明时启用

## Triggers

- 需要确定控制器优化目标时
- 场景未显式声明目标时
- 场景设置阶段需要明确优化方向时

## Examples

### Example 1

Input:

  场景未声明任何优化目标

Output:

  主目标：最大化 Network Service Score；次级目标：无

Notes:

  默认情形

### Example 2

Input:

  场景显式声明最小化总行驶距离

Output:

  主目标：最大化 Network Service Score；次级目标：最小化总行驶距离

Notes:

  次级目标仅在显式声明时启用
