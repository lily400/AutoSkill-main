---
id: "86a88097-0982-53e4-b921-073d94ebbc69"
name: "微状态分类与数量确定"
description: "在已完成微状态分割的前提下，使用 microstates_findnumber 选择最优微状态数量，并用 microstates_classify 将每个时间点映射到微状态模板，产出稳定的模型阶数与逐样本分类标签。"
version: "0.1.0"
tags:
  - "neurokit2"
  - "microstates"
  - "classification"
  - "model_selection"
triggers:
  - "需要选择微状态数量"
  - "需要为每个时间点分配微状态标签"
  - "已有分割结果需要进一步分类"
---

# 微状态分类与数量确定

在已完成微状态分割的前提下，使用 microstates_findnumber 选择最优微状态数量，并用 microstates_classify 将每个时间点映射到微状态模板，产出稳定的模型阶数与逐样本分类标签。

## Prompt

先确认已获得分割结果（微状态模板/分段输出），再调用 microstates_findnumber 评估并确定最优微状态数量，随后调用 microstates_classify 将样本按选定模板分类，输出最优数量与逐样本标签。若尚未完成分割或仅需可视化，不要调用本技能。

## Objective

确定微状态数量并将样本分类到微状态模板
## Applicable Signals

- 已完成微状态分割
- 需要模型阶数选择
- 需要逐时间点微状态标签

## Contraindications

- 尚未完成分割
- 仅需可视化

## Intervention Moves

- 调用 microstates_findnumber 确定最优微状态数量
- 调用 microstates_classify 将样本映射到微状态模板

## Workflow Steps

- 确认已有分割结果作为输入
- 调用 microstates_findnumber 评估并确定最优微状态数量
- 调用 microstates_classify 按选定模板对样本分类
- 输出最优数量与逐样本分类标签

## Constraints

- 必须在分割完成后执行
- 分类需基于已确定的微状态模板

## Cautions

- 微状态数量选择依赖分割质量，分割不可靠时结果不稳定

## Output Contract

- 最优微状态数量与逐样本分类标签

## Triggers

- 需要选择微状态数量
- 需要为每个时间点分配微状态标签
- 已有分割结果需要进一步分类
